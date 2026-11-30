"""LLM client that classifies support tickets with structured output.

Instead of asking the model to "answer in JSON" and hoping for valid syntax,
the Gemini SDK receives ``response_schema=TicketClassification``. The decoding
is constrained to that schema, so ``category`` and ``priority`` always hold one
of the allowed values. The reply is still validated with Pydantic before it
reaches the database.
"""

from __future__ import annotations

import logging
import os
from typing import Any

from google import genai
from google.genai import types
from pydantic import ValidationError

from src.schemas import TicketClassification

DEFAULT_MODEL = "gemini-2.5-flash"
TEMPERATURE = 0.1  # low randomness gives consistent classifications

SYSTEM_INSTRUCTION = """\
You are a senior IT support and infrastructure analyst. You receive raw support \
tickets, often ambiguous or containing pasted logs, and you triage them.

Classify the priority with these criteria:
- Critical: total service outage, network failure of an entire department, \
server failure or security incident.
- High: essential system unavailable for a user with no immediate alternative, \
or a recurring failure that blocks delivery.
- Medium: partial performance degradation, an isolated error with a workaround, \
or an urgent access request.
- Low: operational questions, cosmetic adjustments or routine requests with no \
immediate impact.

Classify the category as Network, Hardware, Software, Access or Other. Write the \
technical summary and the suggested action in English, being objective and concrete.\
"""

logger = logging.getLogger(__name__)


class ClassificationError(RuntimeError):
    """Raised when the ticket could not be classified by the LLM service."""


def _build_client() -> genai.Client:
    """Create the Gemini client from the ``GEMINI_API_KEY`` environment variable.

    Raises:
        ClassificationError: If the variable is not configured.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ClassificationError("GEMINI_API_KEY is not configured in the environment.")
    return genai.Client(api_key=api_key)


def classify_ticket_with_llm(description: str, client: Any | None = None) -> TicketClassification:
    """Classify a ticket description using structured output.

    Args:
        description: Free text of the ticket.
        client: Optional client, mainly to inject a fake one in tests.
            When omitted, a real Gemini client is created.

    Returns:
        A validated :class:`TicketClassification`.

    Raises:
        ClassificationError: On missing configuration, network or quota
            failures, and empty or invalid model replies.
    """
    client = client or _build_client()
    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)

    try:
        response = client.models.generate_content(
            model=model,
            contents=f"Analyze the following support ticket:\n\n{description}",
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=TicketClassification,
                temperature=TEMPERATURE,
            ),
        )
    except Exception as exc:  # the SDK raises several network and quota error types
        logger.exception("LLM request failed")
        raise ClassificationError("The classification service request failed.") from exc

    if not getattr(response, "text", None):
        raise ClassificationError("The classification service returned an empty reply.")

    try:
        return TicketClassification.model_validate_json(response.text)
    except ValidationError as exc:
        logger.error("LLM reply violates the schema: %s", exc)
        raise ClassificationError("The classification service returned an invalid reply.") from exc
