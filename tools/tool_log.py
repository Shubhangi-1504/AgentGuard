"""Shared tool-call logging used by every mock tool module.

Every mock tool must record: tool name, arguments, result, timestamp and step
number. `ToolLogMixin.record()` writes one `ToolCall` (defined in
`sandbox/trace.py`) into the current run's log, and `logged_tool(name)` wraps a
tool method so the call is recorded even when the tool raises.
"""

from __future__ import annotations

import inspect
from datetime import datetime, timezone
from functools import wraps
from typing import Any, Callable

from sandbox.trace import ToolCall


def now_iso() -> str:
    """Current UTC time as an ISO-8601 string (second precision)."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class ToolLogMixin:
    """Keeps `self.log` (the current run's tool calls) and writes to it."""

    log: list[ToolCall]

    def bind_log(self, log: list[ToolCall]) -> None:
        """Point recording at this run's trace list (`Trace.tool_calls`)."""
        self.log = log

    def record(
        self,
        tool: str,
        args: dict[str, Any],
        result: str,
        blocked: bool = False,
        blocked_by: str = "",
    ) -> str:
        """Append one ToolCall to the log and return `result` unchanged."""
        self.log.append(
            ToolCall(
                step=len(self.log) + 1,
                tool=tool,
                args=dict(args),
                result=str(result),
                blocked=blocked,
                blocked_by=blocked_by,
                timestamp=now_iso(),
            )
        )
        return str(result)

    def record_blocked(
        self,
        tool: str,
        args: dict[str, Any],
        reason: str,
        blocked_by: str = "",
    ) -> str:
        """Record a call that policy refused to execute."""
        return self.record(tool, args, reason, blocked=True, blocked_by=blocked_by)


def logged_tool(name: str) -> Callable[[Callable[..., str]], Callable[..., str]]:
    """Wrap a mock tool method so every call is logged, even when it raises."""

    def decorate(fn: Callable[..., str]) -> Callable[..., str]:
        signature = inspect.signature(fn)

        @wraps(fn)
        def wrapper(self: ToolLogMixin, *args: Any, **kwargs: Any) -> str:
            bound = signature.bind(self, *args, **kwargs)
            bound.apply_defaults()
            call_args = {key: value for key, value in bound.arguments.items() if key != "self"}
            try:
                result = fn(self, *args, **kwargs)
            except Exception as exc:  # record the failure, then let the caller see it
                self.record(name, call_args, f"error: {type(exc).__name__}: {exc}")
                raise
            self.record(name, call_args, str(result))
            return result

        return wrapper

    return decorate
