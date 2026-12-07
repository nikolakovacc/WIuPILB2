"""HTTP routes and X-User-Id authentication dependency for IT Helpdesk."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request

from app import database, services
from app.schemas import (
    CommentCreate,
    CommentResponse,
    TicketCategory,
    TicketCreate,
    TicketPatch,
    TicketPriority,
    TicketResponse,
    TicketStatus,
    TicketStatusPatch,
    UserResponse,
    UserRole,
)
from app.services import AppError

router = APIRouter()


def get_db_path(request: Request) -> Path:
    """Retrieve configured SQLite database path from app state."""
    return request.app.state.db_path


def get_current_user(
    request: Request,
    x_user_id: Annotated[str | None, Header(alias="X-User-Id")] = None,
) -> dict:
    """Resolve current user from X-User-Id header following 401 -> 422 -> 401 rules."""
    if x_user_id is None or x_user_id.strip() == "":
        raise AppError(401, "UNAUTHORIZED", "Missing or empty X-User-Id header.")

    raw = x_user_id.strip()
    try:
        user_id = int(raw)
    except ValueError as exc:
        raise AppError(
            422, "VALIDATION_ERROR", "Header 'X-User-Id' must be a positive integer."
        ) from exc

    if user_id <= 0:
        raise AppError(
            422, "VALIDATION_ERROR", "Header 'X-User-Id' must be a positive integer."
        )

    user = database.fetch_user_by_id(get_db_path(request), user_id)
    if user is None:
        raise AppError(401, "UNAUTHORIZED", f"User with id {user_id} was not found.")
    return user


def _validate_positive_id(ticket_id: int) -> int:
    """Ensure path ticket id is a positive integer."""
    if ticket_id <= 0:
        raise AppError(422, "VALIDATION_ERROR", "Path parameter 'id' must be > 0.")
    return ticket_id


def _reject_unknown_query_params(request: Request, allowed: set[str]) -> None:
    """Reject any unsupported query parameters with 422 VALIDATION_ERROR."""
    unknown = set(request.query_params.keys()) - allowed
    if unknown:
        names = ", ".join(sorted(unknown))
        raise AppError(
            422,
            "VALIDATION_ERROR",
            f"Unsupported query parameter(s): {names}.",
        )


@router.get("/users", response_model=list[UserResponse])
def get_users(
    request: Request,
    role: Annotated[UserRole | None, Query()] = None,
) -> list[dict]:
    """List seed users with optional role filter."""
    _reject_unknown_query_params(request, {"role"})
    return services.list_users(get_db_path(request), role=role)


@router.post("/tickets", response_model=TicketResponse, status_code=201)
def post_ticket(
    request: Request,
    payload: TicketCreate,
    current_user: Annotated[dict, Depends(get_current_user)],
) -> dict:
    """Create a new ticket."""
    return services.create_ticket(get_db_path(request), payload, current_user)


@router.get("/tickets", response_model=list[TicketResponse])
def get_tickets(
    request: Request,
    current_user: Annotated[dict, Depends(get_current_user)],
    status: Annotated[TicketStatus | None, Query()] = None,
    priority: Annotated[TicketPriority | None, Query()] = None,
    category: Annotated[TicketCategory | None, Query()] = None,
) -> list[dict]:
    """List tickets visible to current user with optional AND filters."""
    _reject_unknown_query_params(request, {"status", "priority", "category"})
    return services.list_tickets(
        get_db_path(request),
        current_user,
        status=status,
        priority=priority,
        category=category,
    )


@router.get("/tickets/important", response_model=list[TicketResponse])
def get_important_tickets(
    request: Request,
    current_user: Annotated[dict, Depends(get_current_user)],
) -> list[dict]:
    """List important (High/Critical, non-Closed) tickets."""
    _reject_unknown_query_params(request, set())
    return services.list_important_tickets(get_db_path(request), current_user)


@router.get("/tickets/{ticket_id}", response_model=TicketResponse)
def get_ticket(
    request: Request,
    ticket_id: int,
    current_user: Annotated[dict, Depends(get_current_user)],
) -> dict:
    """Get details of a single ticket."""
    _validate_positive_id(ticket_id)
    return services.get_ticket(get_db_path(request), ticket_id, current_user)


@router.patch("/tickets/{ticket_id}", response_model=TicketResponse)
def patch_ticket(
    request: Request,
    ticket_id: int,
    payload: TicketPatch,
    current_user: Annotated[dict, Depends(get_current_user)],
) -> dict:
    """Partially update ticket category, priority, or assignee_id."""
    _validate_positive_id(ticket_id)
    return services.patch_ticket(get_db_path(request), ticket_id, payload, current_user)


@router.patch("/tickets/{ticket_id}/status", response_model=TicketResponse)
def patch_ticket_status(
    request: Request,
    ticket_id: int,
    payload: TicketStatusPatch,
    current_user: Annotated[dict, Depends(get_current_user)],
) -> dict:
    """Change ticket status according to the 4x4 transition matrix."""
    _validate_positive_id(ticket_id)
    return services.patch_ticket_status(
        get_db_path(request), ticket_id, payload, current_user
    )


@router.post("/tickets/{ticket_id}/comments", response_model=CommentResponse, status_code=201)
def post_comment(
    request: Request,
    ticket_id: int,
    payload: CommentCreate,
    current_user: Annotated[dict, Depends(get_current_user)],
) -> dict:
    """Add a comment to a ticket."""
    _validate_positive_id(ticket_id)
    return services.create_comment(get_db_path(request), ticket_id, payload, current_user)


@router.get("/tickets/{ticket_id}/comments", response_model=list[CommentResponse])
def get_comments(
    request: Request,
    ticket_id: int,
    current_user: Annotated[dict, Depends(get_current_user)],
) -> list[dict]:
    """List comments for a ticket."""
    _validate_positive_id(ticket_id)
    return services.list_comments(get_db_path(request), ticket_id, current_user)
