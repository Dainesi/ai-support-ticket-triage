"""Functional battery against the real Gemini API.

Skipped automatically when GEMINI_API_KEY is not set. Run with:
    GEMINI_API_KEY=... pytest tests/test_live_classification.py -v
"""

import os

import pytest

from src.classifier import classify_ticket_with_llm
from src.schemas import Category, Priority

pytestmark = pytest.mark.skipif(
    not os.getenv("GEMINI_API_KEY"), reason="GEMINI_API_KEY is not configured"
)

CASES = [
    (
        "The main switch on the 2nd floor stopped answering ping and the whole "
        "finance department has no access to the ERP.",
        {Category.NETWORK},
        {Priority.CRITICAL},
    ),
    (
        "A workstation beeps three long times on boot and shows no video on the monitor.",
        {Category.HARDWARE},
        {Priority.HIGH, Priority.MEDIUM},
    ),
    (
        "A new intern needs an Active Directory account and access to the shared folder.",
        {Category.ACCESS},
        {Priority.LOW, Priority.MEDIUM},
    ),
]


@pytest.mark.parametrize("description, categories, priorities", CASES)
def test_expected_classification(description, categories, priorities):
    result = classify_ticket_with_llm(description)
    assert result.category in categories
    assert result.priority in priorities
