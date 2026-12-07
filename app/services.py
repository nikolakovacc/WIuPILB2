"""Domain service layer for IT Helpdesk business rules."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from app import database
from app.schemas import CommentCreate, TicketCreate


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


def list_tickets(db_path: Path, current_user: dict) -> list[dict]:
    """List tickets visible to the current user."""
    tickets = database.fetch_all_tickets(db_path)
    if current_user["role"] == "Employee":
        tickets = [t for t in tickets if t["author_id"] == current_user["id"]]
    return tickets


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
