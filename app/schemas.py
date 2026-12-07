"""Pydantic schemas and enums for IT Helpdesk API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator

UserRole = Literal["Employee", "IT Specialist"]
TicketCategory = Literal["Hardware", "Software", "Access"]
TicketStatus = Literal["Open", "In Progress", "Resolved", "Closed"]
TicketPriority = Literal["Not Set", "Low", "Medium", "High", "Critical"]
PatchablePriority = Literal["Low", "Medium", "High", "Critical"]


def _strip_and_validate(value: object, field_name: str, min_len: int, max_len: int) -> str:
    """Ensure value is a string and validate its trimmed length."""
    if not isinstance(value, str):
        raise ValueError(f"Field '{field_name}' must be a string.")
    trimmed = value.strip()
    if len(trimmed) < min_len or len(trimmed) > max_len:
        raise ValueError(
            f"Field '{field_name}' must contain between {min_len} and {max_len} "
            "characters after trimming."
        )
    return trimmed


class UserResponse(BaseModel):
    """Public representation of a system user."""

    id: int
    name: str
    role: UserRole


class TicketCreate(BaseModel):
    """Request body for POST /tickets."""

    model_config = ConfigDict(extra="forbid")

    subject: str
    description: str
    category: TicketCategory

    @field_validator("subject", mode="before")
    @classmethod
    def validate_subject(cls, value: object) -> str:
        """Trim and validate subject length (3..120)."""
        return _strip_and_validate(value, "subject", 3, 120)

    @field_validator("description", mode="before")
    @classmethod
    def validate_description(cls, value: object) -> str:
        """Trim and validate description length (1..2000)."""
        return _strip_and_validate(value, "description", 1, 2000)


class TicketPatch(BaseModel):
    """Request body for PATCH /tickets/{id}."""

    model_config = ConfigDict(extra="forbid")

    category: TicketCategory | None = None
    priority: PatchablePriority | None = None
    assignee_id: StrictInt | None = Field(default=None, gt=0)

    @field_validator("category")
    @classmethod
    def reject_null_category(cls, value: TicketCategory | None) -> TicketCategory:
        """Reject explicit null for category."""
        if value is None:
            raise ValueError("Field 'category' cannot be null.")
        return value

    @field_validator("priority")
    @classmethod
    def reject_null_priority(cls, value: PatchablePriority | None) -> PatchablePriority:
        """Reject explicit null for priority."""
        if value is None:
            raise ValueError("Field 'priority' cannot be null.")
        return value


class TicketStatusPatch(BaseModel):
    """Request body for PATCH /tickets/{id}/status."""

    model_config = ConfigDict(extra="forbid")

    status: TicketStatus


class TicketResponse(BaseModel):
    """Full ticket representation."""

    id: int
    subject: str
    description: str
    category: TicketCategory
    status: TicketStatus
    priority: TicketPriority
    author_id: int
    assignee_id: int | None
    created_at: str


class CommentCreate(BaseModel):
    """Request body for POST /tickets/{id}/comments."""

    model_config = ConfigDict(extra="forbid")

    text: str

    @field_validator("text", mode="before")
    @classmethod
    def validate_text(cls, value: object) -> str:
        """Trim and validate comment text length (1..1000)."""
        return _strip_and_validate(value, "text", 1, 1000)


class CommentResponse(BaseModel):
    """Comment representation."""

    id: int
    ticket_id: int
    author_id: int
    text: str
    created_at: str
