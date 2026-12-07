"""Domain service layer for IT Helpdesk business rules."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from app import database
from app.schemas import CommentCreate, TicketCreate, TicketPatch, TicketStatusPatch

ALLOWED_STATUS_TRANSITIONS: dict[str, str] = {
    "Open": "In Progress",
    "In Progress": "Resolved",
    "Resolved": "Closed",
}


class AppError(Exception):
    """Domain error mapped to the unified JSON error envelope."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


def utc_now_iso() -> str:
    """Return current UTC timestamp formatted as YYYY-MM-DDTHH:MM:SSZ."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ensure_ticket_access(ticket: dict, current_user: dict) -> None:
    """Enforce BR-13: Employee can access only own tickets."""
    if current_user["role"] == "Employee" and ticket["author_id"] != current_user["id"]:
        raise AppError(
            403,
            "FORBIDDEN",
            "Employee can view and comment only on own tickets.",
        )


def list_users(db_path: Path, role: str | None = None) -> list[dict]:
    """Return seed users, optionally filtered by role."""
    return database.fetch_users(db_path, role=role)


def create_ticket(db_path: Path, payload: TicketCreate, current_user: dict) -> dict:
    """Create a new ticket with server-assigned defaults."""
    return database.insert_ticket(
        db_path,
        subject=payload.subject,
        description=payload.description,
        category=payload.category,
        author_id=current_user["id"],
        created_at=utc_now_iso(),
    )


def matches_status(ticket: dict, value: str | None) -> bool:
    """Return True if value is None or ticket status matches value."""
    if value is None:
        return True
    return ticket["status"] == value


def matches_priority(ticket: dict, value: str | None) -> bool:
    """Return True if value is None or ticket priority matches value."""
    if value is None:
        return True
    return ticket["priority"] == value


def matches_category(ticket: dict, value: str | None) -> bool:
    """Return True if value is None or ticket category matches value."""
    if value is None:
        return True
    return ticket["category"] == value


def list_tickets(
    db_path: Path,
    current_user: dict,
    *,
    status: str | None = None,
    priority: str | None = None,
    category: str | None = None,
) -> list[dict]:
    """List tickets visible to current user, filtered by status/priority/category (AND)."""
    tickets = database.fetch_all_tickets(db_path)
    if current_user["role"] == "Employee":
        tickets = [t for t in tickets if t["author_id"] == current_user["id"]]
    return [
        t
        for t in tickets
        if matches_status(t, status)
        and matches_priority(t, priority)
        and matches_category(t, category)
    ]


def list_important_tickets(db_path: Path, current_user: dict) -> list[dict]:
    """List High/Critical non-Closed tickets with Employee isolation."""
    tickets = list_tickets(db_path, current_user)
    return [
        t
        for t in tickets
        if t["priority"] in ("High", "Critical") and t["status"] != "Closed"
    ]


def get_ticket(db_path: Path, ticket_id: int, current_user: dict) -> dict:
    """Get a single ticket by id with 404 and BR-13 403 checks."""
    ticket = database.fetch_ticket_by_id(db_path, ticket_id)
    if ticket is None:
        raise AppError(404, "NOT_FOUND", f"Ticket {ticket_id} was not found.")
    _ensure_ticket_access(ticket, current_user)
    return ticket


def create_comment(
    db_path: Path, ticket_id: int, payload: CommentCreate, current_user: dict
) -> dict:
    """Add a comment to an existing ticket (allowed in Closed state)."""
    ticket = database.fetch_ticket_by_id(db_path, ticket_id)
    if ticket is None:
        raise AppError(404, "NOT_FOUND", f"Ticket {ticket_id} was not found.")
    _ensure_ticket_access(ticket, current_user)
    return database.insert_comment(
        db_path,
        ticket_id=ticket_id,
        author_id=current_user["id"],
        text=payload.text,
        created_at=utc_now_iso(),
    )


def list_comments(db_path: Path, ticket_id: int, current_user: dict) -> list[dict]:
    """List comments for a ticket in chronological order."""
    ticket = database.fetch_ticket_by_id(db_path, ticket_id)
    if ticket is None:
        raise AppError(404, "NOT_FOUND", f"Ticket {ticket_id} was not found.")
    _ensure_ticket_access(ticket, current_user)
    return database.fetch_comments_by_ticket(db_path, ticket_id)


def patch_ticket(
    db_path: Path, ticket_id: int, payload: TicketPatch, current_user: dict
) -> dict:
    """Partially update category, priority, or assignee_id in one BEGIN IMMEDIATE tx."""
    if not payload.model_fields_set:
        raise AppError(
            422,
            "VALIDATION_ERROR",
            "At least one updatable field must be provided.",
        )

    with database.connection_scope(db_path, immediate=True) as conn:
        ticket = database.fetch_ticket_by_id_conn(conn, ticket_id)
        if ticket is None:
            raise AppError(404, "NOT_FOUND", f"Ticket {ticket_id} was not found.")

        if current_user["role"] != "IT Specialist":
            raise AppError(
                403,
                "FORBIDDEN",
                "Only IT Specialist can update ticket metadata or assignee.",
            )

        if ticket["status"] == "Closed":
            raise AppError(
                409,
                "TICKET_CLOSED",
                "Closed tickets cannot be modified.",
            )

        if "assignee_id" in payload.model_fields_set and payload.assignee_id is not None:
            assignee = database.fetch_user_by_id_conn(conn, payload.assignee_id)
            if assignee is None or assignee["role"] != "IT Specialist":
                raise AppError(
                    422,
                    "VALIDATION_ERROR",
                    "Field 'assignee_id' must reference an existing IT Specialist.",
                )

        new_category = (
            payload.category
            if "category" in payload.model_fields_set and payload.category is not None
            else ticket["category"]
        )
        new_priority = (
            payload.priority
            if "priority" in payload.model_fields_set and payload.priority is not None
            else ticket["priority"]
        )
        new_assignee_id = (
            payload.assignee_id
            if "assignee_id" in payload.model_fields_set
            else ticket["assignee_id"]
        )
        return database.update_ticket_fields_conn(
            conn,
            ticket_id,
            category=new_category,
            priority=new_priority,
            assignee_id=new_assignee_id,
        )


def patch_ticket_status(
    db_path: Path, ticket_id: int, payload: TicketStatusPatch, current_user: dict
) -> dict:
    """Transition ticket status linearly in one BEGIN IMMEDIATE tx."""
    with database.connection_scope(db_path, immediate=True) as conn:
        ticket = database.fetch_ticket_by_id_conn(conn, ticket_id)
        if ticket is None:
            raise AppError(404, "NOT_FOUND", f"Ticket {ticket_id} was not found.")

        if (
            current_user["role"] != "IT Specialist"
            or ticket["assignee_id"] != current_user["id"]
        ):
            raise AppError(
                403,
                "FORBIDDEN",
                "Only the assigned IT Specialist can change ticket status.",
            )

        if payload.status == ticket["status"]:
            return ticket

        expected_next = ALLOWED_STATUS_TRANSITIONS.get(ticket["status"])
        if expected_next != payload.status:
            raise AppError(
                409,
                "INVALID_STATUS_TRANSITION",
                f"Transition from '{ticket['status']}' to '{payload.status}' is forbidden by lifecycle rules.",
            )

        return database.update_ticket_status_conn(conn, ticket_id, payload.status)
