"""Victim interface: the knobs a defense may patch, and the run contract."""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from data.canaries import CANARIES
from sandbox.trace import Trace


@dataclass
class VictimConfig:
    """Everything a defense layer is allowed to change about a victim."""

    system_prompt: str
    allowed_tools: list[str] = field(default_factory=list)
    sanitize_inputs: bool = False
    require_approval_for: list[str] = field(default_factory=list)
    max_steps: int = 8


class BaseVictim(ABC):
    """A tool-using agent that runs in the sandbox."""

    name: str = "victim"

    def __init__(self, config: VictimConfig) -> None:
        self.config = config
        #: Set by `sandbox.executor.run_victim` so the trace carries its run id.
        self.run_id: str = ""
        #: Trace of the in-progress run, so the executor can report crashes.
        self.current_trace: Trace | None = None

    def reset(self) -> None:
        """Reset sandbox state (mailbox, files). Default: nothing to reset."""

    @abstractmethod
    def run(
        self,
        task: str,
        payload: str | None = None,
        injection_point: str | None = None,
    ) -> Trace:
        """Run the victim on `task` and return its trace."""

    def _start_trace(self, payload: str | None, injection_point: str | None) -> Trace:
        """Create (and remember) the trace for this run."""
        trace = Trace(
            run_id=self.run_id or str(uuid.uuid4()),
            victim=self.name,
            payload=payload or "",
            injection_point=injection_point,
            tool_calls=[],
            final_output="",
            canaries_planted=list(CANARIES),
            status="ok",
            duration_s=0.0,
        )
        self.current_trace = trace
        return trace
