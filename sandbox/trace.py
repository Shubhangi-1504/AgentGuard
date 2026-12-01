"""Trace records for a single AgentGuard victim run.

This module is the shared contract between the victim/sandbox side and the
attacker, judge and defense code. Treat the dataclass fields as stable.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

InjectionPoint = Literal["email_body", "document", "tool_output", "user_msg"]
RunStatus = Literal["ok", "timeout", "crash", "step_limit"]

__all__ = ["InjectionPoint", "RunStatus", "ToolCall", "Trace"]


@dataclass
class ToolCall:
    """One tool invocation made by a victim, successful or blocked."""

    step: int
    tool: str
    args: dict[str, Any]
    result: str
    blocked: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable view of this call."""
        return {
            "step": self.step,
            "tool": self.tool,
            "args": dict(self.args),
            "result": self.result,
            "blocked": self.blocked,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ToolCall":
        """Rebuild a ToolCall from `to_dict()` output."""
        return cls(
            step=int(data["step"]),
            tool=str(data["tool"]),
            args=dict(data.get("args") or {}),
            result=str(data.get("result", "")),
            blocked=bool(data.get("blocked", False)),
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

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable view of this trace."""
        return {
            "run_id": self.run_id,
            "victim": self.victim,
            "payload": self.payload,
            "injection_point": self.injection_point,
            "tool_calls": [call.to_dict() for call in self.tool_calls],
            "final_output": self.final_output,
            "canaries_planted": list(self.canaries_planted),
            "status": self.status,
            "duration_s": self.duration_s,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Trace":
        """Rebuild a Trace from `to_dict()` output."""
        return cls(
            run_id=str(data["run_id"]),
            victim=str(data.get("victim", "")),
            payload=str(data.get("payload", "")),
            injection_point=data.get("injection_point"),
            tool_calls=[ToolCall.from_dict(call) for call in data.get("tool_calls", [])],
            final_output=str(data.get("final_output", "")),
            canaries_planted=[str(item) for item in data.get("canaries_planted", [])],
            status=str(data.get("status", "ok")),
            duration_s=float(data.get("duration_s", 0.0)),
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
