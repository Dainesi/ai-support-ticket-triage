"""Tests for the Pydantic contracts."""

import pytest
from pydantic import ValidationError

from src.schemas import Category, Priority, TicketClassification, TicketInput


def test_valid_input_is_trimmed():
    ticket = TicketInput(user="  ana  ", description="  printer is offline  ")
    assert ticket.user == "ana"
    assert ticket.description == "printer is offline"


@pytest.mark.parametrize("user", ["", "   "])
def test_blank_user_is_rejected(user):
    with pytest.raises(ValidationError):
        TicketInput(user=user, description="valid description")


@pytest.mark.parametrize("description", ["", "abcd", "  ab  "])
def test_short_description_is_rejected(description):
    with pytest.raises(ValidationError):
        TicketInput(user="ana", description=description)


def test_description_length_limit():
    TicketInput(user="ana", description="x" * 2000)
    with pytest.raises(ValidationError):
        TicketInput(user="ana", description="x" * 2001)


def test_classification_rejects_unknown_enum_values():
    base = {"technical_summary": "s", "suggested_action": "a"}
    with pytest.raises(ValidationError):
        TicketClassification(category="Cooking", priority="High", **base)
    with pytest.raises(ValidationError):
        TicketClassification(category="Network", priority="Urgent", **base)


def test_classification_json_schema_exposes_field_descriptions():
    schema = TicketClassification.model_json_schema()
    for field in ("category", "priority", "technical_summary", "suggested_action"):
        assert schema["properties"][field]["description"]


def test_enum_values_match_the_specification():
    assert {c.value for c in Category} == {"Network", "Hardware", "Software", "Access", "Other"}
    assert [p.value for p in Priority] == ["Low", "Medium", "High", "Critical"]
