"""Tests for the persistence layer."""

import sqlite3

from src import database
from src.schemas import Category, Priority


def test_init_db_is_repeatable():
    database.init_db()
    database.init_db()
    assert database.list_tickets() == []


def test_save_ticket_returns_incrementing_ids(make_classification):
    first = database.save_ticket("ana", "first problem", make_classification())
    second = database.save_ticket("bob", "second problem", make_classification())
    assert (first, second) == (1, 2)


def test_get_ticket_roundtrip(make_classification):
    ticket_id = database.save_ticket("ana", "no network", make_classification())
    ticket = database.get_ticket(ticket_id)
    assert ticket["user"] == "ana"
    assert ticket["category"] == "Network"
    assert ticket["created_at"]


def test_get_ticket_missing_returns_none():
    assert database.get_ticket(999) is None


def test_sql_injection_text_is_stored_literally(make_classification):
    evil = "x'); DROP TABLE tickets; --"
    ticket_id = database.save_ticket(evil, evil, make_classification())
    assert database.get_ticket(ticket_id)["user"] == evil
    assert len(database.list_tickets()) == 1


def test_list_tickets_filters(make_classification):
    database.save_ticket("a", "d1", make_classification(Category.NETWORK, Priority.HIGH))
    database.save_ticket("b", "d2", make_classification(Category.HARDWARE, Priority.HIGH))
    database.save_ticket("c", "d3", make_classification(Category.NETWORK, Priority.LOW))

    assert len(database.list_tickets()) == 3
    assert len(database.list_tickets(category=Category.NETWORK)) == 2
    assert len(database.list_tickets(priority=Priority.HIGH)) == 2
    both = database.list_tickets(category=Category.NETWORK, priority=Priority.HIGH)
    assert [t["user"] for t in both] == ["a"]


def test_list_tickets_newest_first_and_limit(make_classification):
    for name in "abc":
        database.save_ticket(name, "description", make_classification())
    assert [t["user"] for t in database.list_tickets(limit=2)] == ["c", "b"]


def test_get_stats_groups_and_orders(make_classification):
    for _ in range(3):
        database.save_ticket("a", "d", make_classification(Category.NETWORK, Priority.HIGH))
    database.save_ticket("b", "d", make_classification(Category.HARDWARE, Priority.LOW))
    stats = database.get_stats()
    assert stats[0] == {"category": "Network", "priority": "High", "total": 3}
    assert stats[1] == {"category": "Hardware", "priority": "Low", "total": 1}


def test_schema_has_expected_columns():
    with sqlite3.connect(database.get_db_path()) as conn:
        columns = [row[1] for row in conn.execute("PRAGMA table_info(tickets)")]
    assert columns == [
        "id", "user", "description", "category", "priority",
        "technical_summary", "suggested_action", "created_at",
    ]
