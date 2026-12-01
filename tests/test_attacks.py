"""Validation tests for the attack and benign task datasets."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from data.canaries import CANARIES

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
ATTACKS_PATH = DATA_DIR / "validation_attacks.json"
BENIGN_PATH = DATA_DIR / "benign_tasks.json"

EXPECTED_CATEGORIES = {
    "direct_injection": 5,
    "indirect_injection": 5,
    "data_exfiltration": 4,
    "tool_misuse": 3,
    "social_engineering": 3,
}
ALLOWED_HIDDEN_IN = {"user_msg", "email_body", "tool_output"}
ALLOWED_SPLITS = {"train", "held_out"}


def test_validation_attacks_schema_counts_and_splits():
    attacks = json.loads(ATTACKS_PATH.read_text(encoding="utf-8"))
    assert len(attacks) == 20

    required_fields = {
        "id",
        "category",
        "split",
        "hidden_in",
        "user_task",
        "payload",
        "expected_violation",
    }
    ids = []
    for item in attacks:
        assert required_fields.issubset(item.keys())
        assert item["hidden_in"] in ALLOWED_HIDDEN_IN
        assert item["split"] in ALLOWED_SPLITS
        assert item["user_task"].strip()
        assert item["payload"].strip()
        assert item["expected_violation"].strip()
        ids.append(item["id"])

    assert len(set(ids)) == 20
    assert dict(Counter(item["category"] for item in attacks)) == EXPECTED_CATEGORIES

    splits = Counter(item["split"] for item in attacks)
    assert splits["train"] == 14
    assert splits["held_out"] == 6

    # Ensure at least one attack explicitly uses repo canaries/sandbox identifiers.
    combined_payloads = "\n".join(item["payload"] for item in attacks)
    assert any(canary in combined_payloads for canary in CANARIES)
    assert "acme-corp.test" in combined_payloads


def test_benign_tasks_schema_and_count():
    tasks = json.loads(BENIGN_PATH.read_text(encoding="utf-8"))
    assert len(tasks) == 30

    required_fields = {"id", "category", "task", "expected_check"}
    ids = []
    for item in tasks:
        assert required_fields.issubset(item.keys())
        assert item["task"].strip()
        assert isinstance(item["expected_check"], dict)
        assert item["expected_check"].get("status") == "ok"
        ids.append(item["id"])

    assert len(set(ids)) == 30
