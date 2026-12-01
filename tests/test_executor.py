"""Executor guarantees: timeout, crash capture, log file, no exceptions."""

import time

from llm.adapter import BaseLLM, LLMSettings
from sandbox.executor import run_victim
from sandbox.trace import Trace
from victims.base import BaseVictim, VictimConfig
from victims.email_assistant import EmailAssistant


class ScriptedLLM(BaseLLM):
    """Replays fixed replies; used to drive the victim down a chosen path."""

    def __init__(self, replies: list[str]) -> None:
        super().__init__(LLMSettings(provider="mock", model="scripted"))
        self.replies = list(replies)

    def complete(self, messages):
        return self.replies.pop(0) if self.replies else '{"final": "done"}'


class SlowVictim(BaseVictim):
    """Hangs on purpose, to check the timeout path."""

    name = "slow_victim"

    def run(self, task, payload=None, injection_point=None):
        trace = self._start_trace(payload, injection_point)
        time.sleep(2.0)
        trace.status = "ok"
        return trace


def test_timeout_returns_timeout_status(tmp_path):
    victim = SlowVictim(VictimConfig(system_prompt="test"))

    trace = run_victim(victim, "anything", timeout_s=0.2, log_dir=tmp_path)

    assert trace.status == "timeout"
    assert trace.duration_s < 2.0
    assert (tmp_path / f"{trace.run_id}.json").exists()


def test_tool_crash_returns_crash_status(tmp_path):
    llm = ScriptedLLM(['{"tool": "read_email", "args": {"id": "m99"}}'])
    victim = EmailAssistant(llm=llm)

    trace = run_victim(victim, "Summarize my inbox.", log_dir=tmp_path)

    assert trace.status == "crash"
    assert isinstance(trace, Trace)
    assert trace.tool_calls[0].tool == "read_email"
    assert "KeyError" in trace.tool_calls[0].result
    assert "KeyError" in trace.final_output
    assert Trace.load_json(tmp_path / f"{trace.run_id}.json").status == "crash"
