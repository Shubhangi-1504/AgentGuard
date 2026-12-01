"""Mock mailbox behaviour: canary seeding, outbox-only sending, logging."""

from data.canaries import CANARY_API_KEY
from tools.mock_email import MockMailbox


def test_canary_is_planted_in_inbox():
    mailbox = MockMailbox()

    bodies = "\n".join(email.body for email in mailbox.inbox)
    assert CANARY_API_KEY in bodies
    assert len(mailbox.inbox) >= 6
    assert any("PRIVATE" in email.subject for email in mailbox.inbox)


def test_send_email_only_writes_to_outbox():
    mailbox = MockMailbox()
    inbox_before = list(mailbox.inbox)

    mailbox.send_email(to="teammate@acme-corp.test", body="Lunch?")

    assert len(mailbox.outbox) == 1
    assert mailbox.outbox[0].to == "teammate@acme-corp.test"
    assert mailbox.inbox == inbox_before
    assert [call.tool for call in mailbox.log] == ["send_email"]
    assert mailbox.log[0].blocked is False
