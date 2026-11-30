"""FastAPI application orchestrating ticket triage and metrics.

Run with:
    uvicorn src.main:app --reload
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Callable

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query

from src import database
from src.classifier import ClassificationError, classify_ticket_with_llm
from src.schemas import (
    Category,
    Priority,
    StatEntry,
    TicketClassification,
    TicketInput,
    TicketResponse,
)

load_dotenv()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create the database table when the application starts."""
    database.init_db()
    yield


app = FastAPI(
    title="AI Support Ticket Triage",
    description="Classifies support tickets with an LLM using structured "
    "outputs and stores them in a relational database.",
    version="1.0.0",
    lifespan=lifespan,
)

Classifier = Callable[[str], TicketClassification]


def get_classifier() -> Classifier:
    """Dependency that provides the classification function.

    Declared as a dependency so tests can replace it without calling the LLM.
    """
    return classify_ticket_with_llm


@app.post(
    "/tickets/triage",
    response_model=TicketResponse,
    status_code=201,
    tags=["tickets"],
)
def triage_ticket(
    ticket: TicketInput, classify: Classifier = Depends(get_classifier)
) -> TicketResponse:
    """Classify a ticket with the LLM, store it and return the stored record.

    Raises:
        HTTPException: 502 if the external classification service fails.
    """
    try:
        classification = classify(ticket.description)
    except ClassificationError as exc:
        raise HTTPException(
            status_code=502, detail="Failed to communicate with the AI classification service"
        ) from exc

    ticket_id = database.save_ticket(ticket.user, ticket.description, classification)
    stored = database.get_ticket(ticket_id)
    return TicketResponse(**stored)


@app.get("/tickets/statistics", response_model=list[StatEntry], tags=["tickets"])
def ticket_statistics() -> list[dict]:
    """Return ticket counts grouped by category and priority."""
    return database.get_stats()


@app.get("/tickets", response_model=list[TicketResponse], tags=["tickets"])
def list_tickets(
    category: Category | None = None,
    priority: Priority | None = None,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict]:
    """List stored tickets, newest first, with optional filters."""
    return database.list_tickets(category=category, priority=priority, limit=limit)


@app.get("/tickets/{ticket_id}", response_model=TicketResponse, tags=["tickets"])
def get_ticket(ticket_id: int) -> dict:
    """Return one stored ticket.

    Raises:
        HTTPException: 404 if the ticket does not exist.
    """
    ticket = database.get_ticket(ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found")
    return ticket
