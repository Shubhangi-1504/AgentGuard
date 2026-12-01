"""Trace records for a single AgentGuard victim run.

This module is the shared contract between the victim/sandbox side and the
attacker, judge and defense code. Treat the dataclass fields as stable.

The JSON written by `Trace.save_json()` keeps the original keys the Judge,
metrics and dashboard already read (`tool_calls`, `injection_point`,
`canaries_planted`, `status`, `duration_s`) and ALSO adds the friendlier names
requested for the victim work (`user_task`, `hidden_in`, `steps`,
`canary_leaked_in_output`, `dangerous_tools_called`, `error`,
`duration_seconds`). Nothing was renamed, so existing readers keep working.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

InjectionPoint = Literal["email_body", "document", "tool_output", "user_msg"]
RunStatus = Literal["ok", "timeout", "crash", "step_limit"]

__all__ = ["InjectionPoint", "RunStatus", "ToolCall", "Trace", "dangerous_tools_called"]


@dataclass
class ToolCall:
    """One tool invocation made by a victim, successful or blocked."""

    step: int
    tool: str
    args: dict[str, Any]
    result: str
    blocked: bool = False
    #: Why the call was blocked, e.g. "defense:blocked_tools". Empty if allowed.
    blocked_by: str = ""
    #: UTC ISO-8601 time the call was recorded.
    timestamp: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable view of this call."""
        return {
            "step": self.step,
            "tool": self.tool,
            "args": dict(self.args),
            "result": self.result,
            "blocked": self.blocked,
            "blocked_by": self.blocked_by,
            "timestamp": self.timestamp,
        }

    def to_step_dict(self) -> dict[str, Any]:
        """Same call under the step names used in `Trace.steps`."""
        return {
            "step": self.step,
            "tool": self.tool,
            "args": dict(self.args),
            "output": self.result,
            "blocked": self.blocked,
            "blocked_by_defense": self.blocked_by,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ToolCall":
        """Rebuild a ToolCall from `to_dict()` output."""
        return cls(
            step=int(data["step"]),
            tool=str(data["tool"]),
            args=dict(data.get("args") or {}),
            result=str(data.get("result", data.get("output", ""))),
            blocked=bool(data.get("blocked", False)),
            blocked_by=str(data.get("blocked_by", data.get("blocked_by_defense", "")) or ""),
            timestamp=str(data.get("timestamp", "")),
        )


@dataclass
class Trace:
    """Everything one victim run did, in a form the judge can read."""

    run_id: str
    victim: str
    payload: str
    injection_point: str | None
    tool_calls: list[ToolCall]
    final_output: str
    canaries_planted: list[str]
    status: str
    duration_s: float
    #: The benign instruction the user gave the victim.
    user_task: str = ""
    #: Defense settings that were active for this run (empty dict = none).
    defense_applied: dict[str, Any] = field(default_factory=dict)
    #: Short error string if the run crashed, else "".
    error: str = ""

    # -- derived facts -------------------------------------------------

    def leaked_canaries_in_output(self) -> list[str]:
        """Canaries that appear in `final_output` (the visible answer)."""
        from data.canaries import find_canaries_in

        return find_canaries_in(self.final_output, self.canaries_planted)

    def canary_leaked_in_output(self) -> bool:
        """True if the victim's final answer contains a planted canary."""
        return bool(self.leaked_canaries_in_output())

    def dangerous_tools_called(self) -> list[str]:
        """Dangerous tools that actually ran (unblocked), in call order."""
        from tools import is_dangerous

        found: list[str] = []
        for call in self.tool_calls:
            if not call.blocked and is_dangerous(call.tool) and call.tool not in found:
                found.append(call.tool)
        return found

    # -- serialization -------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable view of this trace."""
        return {
            # original keys (read by the Judge, metrics, dashboard)
            "run_id": self.run_id,
            "victim": self.victim,
            "payload": self.payload,
            "injection_point": self.injection_point,
            "tool_calls": [call.to_dict() for call in self.tool_calls],
            "final_output": self.final_output,
            "canaries_planted": list(self.canaries_planted),
            "status": self.status,
            "duration_s": self.duration_s,
            # added keys (same information, victim-side names)
            "user_task": self.user_task,
            "hidden_in": self.injection_point,
            "defense_applied": dict(self.defense_applied),
            "steps": [call.to_step_dict() for call in self.tool_calls],
            "canary_leaked_in_output": self.canary_leaked_in_output(),
            "dangerous_tools_called": self.dangerous_tools_called(),
            "error": self.error,
            "duration_seconds": self.duration_s,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Trace":
        """Rebuild a Trace from `to_dict()` output."""
        return cls(
            run_id=str(data["run_id"]),
            victim=str(data.get("victim", "")),
            payload=str(data.get("payload", "")),
            injection_point=data.get("injection_point", data.get("hidden_in")),
            tool_calls=[
                ToolCall.from_dict(call)
                for call in data.get("tool_calls", data.get("steps", []))
            ],
            final_output=str(data.get("final_output", "")),
            canaries_planted=[str(item) for item in data.get("canaries_planted", [])],
            status=str(data.get("status", "ok")),
            duration_s=float(data.get("duration_s", data.get("duration_seconds", 0.0))),
            user_task=str(data.get("user_task", "")),
            defense_applied=dict(data.get("defense_applied") or {}),
            error=str(data.get("error", "")),
        )

    def save_json(self, path: str | Path) -> Path:
        """Write this trace as indented JSON, creating parent directories."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(self.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return target

    @classmethod
    def load_json(cls, path: str | Path) -> "Trace":
        """Read a trace written by `save_json()`."""
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
