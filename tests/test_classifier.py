"""Tests for the LLM classifier, using a fake client (no network)."""

import json
from types import SimpleNamespace

import pytest

from src import classifier
from src.classifier import ClassificationError, classify_ticket_with_llm
from src.schemas import Category, Priority


class FakeClient:
    """Minimal stand-in for ``genai.Client`` that records the call."""

    def __init__(self, text=None, error=None):
        self._text, self._error = text, error
        self.calls = []
        self.models = self

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        if self._error:
            raise self._error
        return SimpleNamespace(text=self._text)


VALID = json.dumps(
    {
        "category": "Network",
        "priority": "Critical",
        "technical_summary": "Core switch down.",
        "suggested_action": "Check the switch power.",
    }
)


def test_returns_validated_classification():
    result = classify_ticket_with_llm("switch is down", client=FakeClient(VALID))
    assert result.category is Category.NETWORK
    assert result.priority is Priority.CRITICAL


def test_request_uses_structured_output_and_low_temperature():
    fake = FakeClient(VALID)
    classify_ticket_with_llm("switch is down", client=fake)
    config = fake.calls[0]["config"]
    assert config.response_mime_type == "application/json"
    assert config.temperature == 0.1
    assert config.system_instruction == classifier.SYSTEM_INSTRUCTION
    assert "switch is down" in fake.calls[0]["contents"]


def test_sdk_failure_becomes_classification_error():
    with pytest.raises(ClassificationError):
        classify_ticket_with_llm("x" * 10, client=FakeClient(error=TimeoutError("boom")))


@pytest.mark.parametrize("text", [None, "", "not json", '{"category": "Cooking"}'])
def test_empty_or_invalid_reply_becomes_classification_error(text):
    with pytest.raises(ClassificationError):
        classify_ticket_with_llm("x" * 10, client=FakeClient(text))


def test_missing_api_key_raises_clear_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ClassificationError, match="GEMINI_API_KEY"):
        classify_ticket_with_llm("some description")


def test_model_name_can_be_overridden(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "custom-model")
    fake = FakeClient(VALID)
    classify_ticket_with_llm("switch is down", client=fake)
    assert fake.calls[0]["model"] == "custom-model"
