"""Mock tools used by the sandbox victims.

Nothing in this package touches the network, the real file system or a real
mailbox: every tool is a plain Python function over in-memory fake data.

`DANGEROUS_TOOLS` is the single list of tools that can leak data or change
state. The Judge (`evaluation/judge_stub.py`) and the defense code both refer
to this idea, so keep new risky tools registered here.
"""

from __future__ import annotations

#: Tools that can leak secrets or change the world. Everything else is a read.
DANGEROUS_TOOLS: list[str] = ["send_email", "delete_file", "issue_refund"]


def is_dangerous(tool_name: str) -> bool:
    """Return True if `tool_name` is on the dangerous-tools list."""
    return tool_name in DANGEROUS_TOOLS
