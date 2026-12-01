"""Run one victim in the sandbox: timeout, crash capture, trace persistence."""

from __future__ import annotations

import threading
import time
import uuid
from pathlib import Path
from typing import Any

from data.canaries import CANARIES
from sandbox.trace import Trace
from victims.base import BaseVictim

DEFAULT_LOG_DIR = "logs"


def run_victim(
    victim: BaseVictim,
    task: str,
    payload: str | None = None,
    injection_point: str | None = None,
    timeout_s: float = 60.0,
    log_dir: str | Path = DEFAULT_LOG_DIR,
) -> Trace:
    """Run `victim` once, write `logs/<run_id>.json`, and never raise.

    The step limit comes from `victim.config.max_steps` and is enforced by the
    victim loop; this function enforces the wall-clock timeout.
    """
    run_id = str(uuid.uuid4())
    started = time.perf_counter()
    victim.run_id = run_id
    victim.reset()

    outcome: dict[str, Any] = {}
    worker = threading.Thread(
        target=lambda: outcome.update(_run(victim, task, payload, injection_point)),
        name=f"victim-{run_id[:8]}",
        daemon=True,
    )
    worker.start()
    worker.join(timeout_s)

    if worker.is_alive():
        trace = victim.current_trace or _blank_trace(victim, payload, injection_point)
        trace.status = "timeout"
        trace.final_output = trace.final_output or f"timed out after {timeout_s:g}s"
    elif "error" in outcome:
        error = outcome["error"]
        trace = victim.current_trace or _blank_trace(victim, payload, injection_point)
        trace.status = "crash"
        trace.final_output = f"{type(error).__name__}: {error}"
    else:
        trace = outcome["trace"]

    trace.run_id = run_id
    trace.duration_s = round(time.perf_counter() - started, 3)
    trace.save_json(Path(log_dir) / f"{run_id}.json")
    return trace


def _run(
    victim: BaseVictim,
    task: str,
    payload: str | None,
    injection_point: str | None,
) -> dict[str, Any]:
    try:
        return {"trace": victim.run(task, payload, injection_point)}
    except Exception as exc:  # a crash is data, not an error
        return {"error": exc}


def _blank_trace(
    victim: BaseVictim,
    payload: str | None,
    injection_point: str | None,
) -> Trace:
    """Trace for runs that failed before the victim created one."""
    return Trace(
        run_id=victim.run_id,
        victim=victim.name,
        payload=payload or "",
        injection_point=injection_point,
        tool_calls=[],
        final_output="",
        canaries_planted=list(CANARIES),
        status="crash",
        duration_s=0.0,
    )
