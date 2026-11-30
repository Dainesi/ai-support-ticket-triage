"""Shared fixtures for the test suite."""

import pytest
from fastapi.testclient import TestClient

from src import database
from src.main import app, get_classifier
from src.schemas import Category, Priority, TicketClassification


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Point every test to its own temporary database."""
    monkeypatch.setenv("TICKETS_DB_PATH", str(tmp_path / "tickets.db"))
    database.init_db()


@pytest.fixture
def make_classification():
    """Factory for valid classification objects."""

    def _make(category=Category.NETWORK, priority=Priority.HIGH):
        return TicketClassification(
            category=category,
            priority=priority,
            technical_summary="Summary of the problem.",
            suggested_action="Check the device.",
        )

    return _make


@pytest.fixture
def client(make_classification):
    """API client whose classifier is replaced by a deterministic fake."""
    app.dependency_overrides[get_classifier] = lambda: (lambda description: make_classification())
    yield TestClient(app)
    app.dependency_overrides.clear()
