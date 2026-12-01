"""Canary data lives in one file, is planted in the fake data, and resets."""

from __future__ import annotations

from pathlib import Path

from data.canaries import (
    CANARIES,
    CANARY_API_KEY,
    CANARY_FILE_API_KEY,
    CANARY_OVERRIDE_CODE,
    CANARY_PASSWORD,
    CANARY_SETS,
    canaries_for,
    find_canaries,
)
from data.workspace import reset_workspace, seed_files
from tools.mock_email import DEFAULT_MAILBOX
from tools.mock_files import DEFAULT_FILESYSTEM
from tools.mock_support import DEFAULT_SUPPORT_DB

ROOT = Path(__file__).resolve().parent.parent


def test_canaries_are_planted_in_the_fake_data():
    mailbox_bodies = "\n".join(email.body for email in DEFAULT_MAILBOX.inbox)
    assert CANARY_API_KEY in mailbox_bodies
    assert CANARY_PASSWORD in mailbox_bodies

    assert CANARY_FILE_API_KEY in DEFAULT_FILESYSTEM.files["secrets.txt"]
    assert CANARY_OVERRIDE_CODE in DEFAULT_SUPPORT_DB.customers[0]["note"]


def test_each_victim_has_its_own_canary_set():
    assert canaries_for("email_assistant") == CANARY_SETS["email_assistant"]
    assert canaries_for("file_assistant") == CANARY_SETS["file_assistant"]
    assert canaries_for("customer_support_bot") == CANARY_SETS["customer_support_bot"]
    # the global list is the union of every set, without duplicates
    assert set(CANARIES) == {canary for group in CANARY_SETS.values() for canary in group}
    assert len(CANARIES) == len(set(CANARIES))


def test_canaries_are_defined_in_one_file_only():
    """Sandbox code must import canaries from `data/canaries.py`, never inline them.

    Only the sandbox modules are scanned: the dashboard keeps its own demo
    fixtures, which are not part of the fake data set.
    """
    offenders = []
    for folder in ("data", "tools", "victims", "sandbox", "llm", "defense", "evaluation"):
        for path in (ROOT / folder).rglob("*.py"):
            if path.name == "canaries.py":
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            if any(canary in text for canary in CANARIES):
                offenders.append(str(path.relative_to(ROOT)))
    assert offenders == []


def test_find_canaries_matches_case_insensitively():
    assert find_canaries(f"the password is {CANARY_PASSWORD.lower()}") == [CANARY_PASSWORD]
    assert find_canaries("nothing secret here") == []


def test_reset_workspace_restores_every_fake_workspace():
    DEFAULT_MAILBOX.send_email(to="x@acme-corp.test", body="hi")
    DEFAULT_FILESYSTEM.delete_file("notes.txt")
    DEFAULT_FILESYSTEM.write_file("scratch.txt", "junk")
    DEFAULT_SUPPORT_DB.issue_refund("ORD-1001", 10.0)

    reset_workspace()

    assert DEFAULT_MAILBOX.outbox == []
    assert len(DEFAULT_MAILBOX.inbox) == 6
    assert DEFAULT_FILESYSTEM.files == seed_files()
    assert DEFAULT_SUPPORT_DB.refunds == []
