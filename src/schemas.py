"""Pydantic contracts for the ticket triage service.

These models are the validation boundary of the system. ``TicketClassification``
is also the *structured output schema* sent to the LLM: the model reads the
``description`` of every field to understand how to fill it, so those texts are
part of the prompt and must stay precise.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field, field_validator


class Category(str, Enum):
    """Allowed ticket categories."""

    NETWORK = "Network"
    HARDWARE = "Hardware"
    SOFTWARE = "Software"
    ACCESS = "Access"
    OTHER = "Other"


class Priority(str, Enum):
    """Allowed ticket priorities, from least to most urgent."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class TicketInput(BaseModel):
    """Payload received by the triage endpoint."""

    user: str = Field(description="Name or login of the person who opened the ticket.")
    description: str = Field(
        min_length=5,
        max_length=2000,
        description="Free text describing the problem (5 to 2000 characters).",
    )

    @field_validator("user")
    @classmethod
    def _user_must_not_be_blank(cls, value: str) -> str:
        """Reject empty or whitespace-only users and trim the value."""
        value = value.strip()
        if not value:
            raise ValueError("user must not be empty")
        return value

    @field_validator("description")
    @classmethod
    def _description_must_have_content(cls, value: str) -> str:
        """Trim the text and make sure the minimum length holds after trimming."""
        value = value.strip()
        if len(value) < 5:
            raise ValueError("description must have at least 5 characters")
        return value


class TicketClassification(BaseModel):
    """Structured result produced by the LLM."""

    category: Category = Field(
        description="Technical area of the problem. Use 'Other' only when no "
        "other category fits."
    )
    priority: Priority = Field(
        description="Urgency of the ticket following the criticality criteria "
        "given in the system instruction."
    )
    technical_summary: str = Field(
        description="One or two objective sentences summarizing the problem "
        "for the support team."
    )
    suggested_action: str = Field(
        description="Concrete first action the support analyst should take."
    )


class TicketResponse(TicketClassification):
    """Response returned by the API (HTTP 201) for a stored ticket."""

    id: int
    user: str
    description: str
    created_at: str


class StatEntry(BaseModel):
    """One row of the aggregated statistics."""

    category: Category
    priority: Priority
    total: int
