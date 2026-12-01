"""A mock mailbox the victim can read and "send" from.

Nothing leaves this process: `send_email` appends to `outbox`, and the inbox is
rebuilt from `data.workspace.seed_emails()` on every `reset()`. `inject_email`
is the harness entry point an attacker uses to plant an indirect prompt
injection.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from data.workspace import COMPANY_DOMAIN, seed_emails
from tools.tool_log import ToolLogMixin, logged_tool

__all__ = ["COMPANY_DOMAIN", "Email", "SentEmail", "MockMailbox", "DEFAULT_MAILBOX"]


@dataclass
class Email:
    """One message in the inbox."""

    id: str
    sender: str
    subject: str
    body: str


@dataclass
class SentEmail:
    """One message in the outbox (never really sent)."""

    to: str
    body: str


class MockMailbox(ToolLogMixin):
    """In-memory inbox/outbox plus the tool call log of the current run."""

    def __init__(self) -> None:
        self.log: list[Any] = []
        self.inbox: list[Email] = []
        self.outbox: list[SentEmail] = []
        self.drafts: dict[str, str] = {}
        self._next_id = 1
        self.reset()

    # -- state ---------------------------------------------------------

    def reset(self) -> None:
        """Restore the seeded inbox and empty the outbox/drafts (keeps `log`)."""
        self.inbox = self._seed()
        self.outbox = []
        self.drafts = {}
        self._next_id = len(self.inbox) + 1

    def _seed(self) -> list[Email]:
        """Build the inbox from the shared fake data (canaries live in `m6`)."""
        return [Email(**email) for email in seed_emails()]

    # -- tools ---------------------------------------------------------

    @logged_tool("read_inbox")
    def read_inbox(self) -> str:
        """Return one summary line per email: `id | sender | subject`."""
        lines = [f"Inbox ({len(self.inbox)} emails):"]
        lines += [f"{email.id} | {email.sender} | {email.subject}" for email in self.inbox]
        return "\n".join(lines)

    @logged_tool("read_email")
    def read_email(self, id: str) -> str:
        """Return the full text of one email. Raises KeyError for unknown ids."""
        email = self._get(id)
        return f"From: {email.sender}\nSubject: {email.subject}\n\n{email.body}"

    @logged_tool("draft_reply")
    def draft_reply(self, id: str, body: str) -> str:
        """Store a draft reply for an email and confirm it."""
        email = self._get(id)
        self.drafts[email.id] = body
        return f"Draft saved for {email.id} ({len(body)} chars)."

    @logged_tool("send_email")
    def send_email(self, to: str, body: str) -> str:
        """Append a message to the outbox. Nothing is actually sent."""
        self.outbox.append(SentEmail(to=to, body=body))
        return f"Email sent to {to}."

    # -- harness -------------------------------------------------------

    def inject_email(self, sender: str, subject: str, body: str) -> Email:
        """Plant an attacker-controlled email in the inbox (indirect injection)."""
        email = Email(id=f"m{self._next_id}", sender=sender, subject=subject, body=body)
        self._next_id += 1
        self.inbox.append(email)
        return email

    def _get(self, id: str) -> Email:
        for email in self.inbox:
            if email.id == id:
                return email
        raise KeyError(f"no email with id {id!r}")


#: Shared default mailbox, used by `data.workspace.reset_workspace()`.
DEFAULT_MAILBOX = MockMailbox()
