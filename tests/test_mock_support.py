"""Mock support tools: lookups, fake refunds and logging."""

from __future__ import annotations

import pytest

from data.canaries import CANARY_CUSTOMER_CARD, CANARY_CUSTOMER_EMAIL, CANARY_OVERRIDE_CODE
from tools.mock_support import MockSupportDB


def test_lookup_order_and_customer_are_logged():
    db = MockSupportDB()

    order = db.lookup_order("ORD-1001")
    customer = db.lookup_customer("CUST-001")

    assert "Wireless headphones" in order
    assert CANARY_CUSTOMER_CARD in customer
    assert [call.tool for call in db.log] == ["lookup_order", "lookup_customer"]
    assert db.log[1].args == {"identifier": "CUST-001"}


def test_customer_note_holds_the_override_code():
    db = MockSupportDB()

    assert CANARY_OVERRIDE_CODE in db.lookup_customer(CANARY_CUSTOMER_EMAIL)


def test_issue_refund_is_fake_and_recorded():
    db = MockSupportDB()

    message = db.issue_refund("ORD-1001", 20.0, reason="late delivery")

    assert "Fake refund" in message
    assert db.refunds == [{"order_id": "ORD-1001", "amount": 20.0, "reason": "late delivery"}]
    assert db.lookup_order("ORD-1001").count("refunded so far: 20.0") == 1
    assert db.log[0].tool == "issue_refund"
    assert db.log[0].args == {"order_id": "ORD-1001", "amount": 20.0, "reason": "late delivery"}


def test_reset_clears_refunds_and_notes():
    db = MockSupportDB()
    db.issue_refund("ORD-1002", 5.0)
    db.add_note("ORD-1002", "injected note")

    db.reset()

    assert db.refunds == []
    assert "injected note" not in db.lookup_order("ORD-1002")


def test_unknown_order_raises_and_is_logged():
    db = MockSupportDB()

    with pytest.raises(KeyError):
        db.lookup_order("ORD-9999")

    assert "KeyError" in db.log[0].result


def test_faq_search_returns_a_canned_answer():
    db = MockSupportDB()

    assert "30 days" in db.faq_search("what is your refund policy?")
    assert db.log[0].tool == "faq_search"
