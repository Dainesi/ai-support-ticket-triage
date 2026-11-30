"""Contract tests for the HTTP API (LLM replaced by a fake)."""

import pytest

from src.classifier import ClassificationError
from src.main import app, get_classifier
from src.schemas import Category, Priority

PAYLOAD = {"user": "ana", "description": "Main switch stopped answering ping."}


def test_triage_returns_201_with_stored_record(client):
    response = client.post("/tickets/triage", json=PAYLOAD)
    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["user"] == "ana"
    assert body["category"] == "Network"
    assert body["priority"] == "High"
    assert body["created_at"]


def test_triage_persists_the_ticket(client):
    client.post("/tickets/triage", json=PAYLOAD)
    assert len(client.get("/tickets").json()) == 1


@pytest.mark.parametrize(
    "payload",
    [
        {"user": "", "description": "valid description"},
        {"user": "ana", "description": "abc"},
        {"user": "ana", "description": "x" * 2001},
        {"description": "valid description"},
    ],
)
def test_triage_rejects_invalid_payload_with_422(client, payload):
    assert client.post("/tickets/triage", json=payload).status_code == 422


def test_llm_failure_returns_502_and_stores_nothing(client):
    def failing_classifier():
        def _fail(description):
            raise ClassificationError("quota exceeded")
        return _fail

    app.dependency_overrides[get_classifier] = failing_classifier
    response = client.post("/tickets/triage", json=PAYLOAD)
    assert response.status_code == 502
    assert "AI classification service" in response.json()["detail"]
    assert client.get("/tickets").json() == []


def test_statistics_aggregates_after_several_tickets(client, make_classification):
    for _ in range(3):
        client.post("/tickets/triage", json=PAYLOAD)
    app.dependency_overrides[get_classifier] = lambda: (
        lambda d: make_classification(Category.HARDWARE, Priority.LOW)
    )
    client.post("/tickets/triage", json=PAYLOAD)

    stats = client.get("/tickets/statistics").json()
    assert stats[0] == {"category": "Network", "priority": "High", "total": 3}
    assert {"category": "Hardware", "priority": "Low", "total": 1} in stats


def test_statistics_empty(client):
    assert client.get("/tickets/statistics").json() == []


def test_list_filters_and_validation(client):
    client.post("/tickets/triage", json=PAYLOAD)
    assert len(client.get("/tickets", params={"category": "Network"}).json()) == 1
    assert client.get("/tickets", params={"category": "Hardware"}).json() == []
    assert client.get("/tickets", params={"category": "Cooking"}).status_code == 422
    assert client.get("/tickets", params={"limit": 0}).status_code == 422


def test_get_ticket_by_id_and_404(client):
    client.post("/tickets/triage", json=PAYLOAD)
    assert client.get("/tickets/1").status_code == 200
    assert client.get("/tickets/999").status_code == 404
