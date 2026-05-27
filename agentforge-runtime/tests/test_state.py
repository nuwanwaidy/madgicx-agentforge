"""Smoke tests for runtime state module."""
from agentforge_runtime.state import AgentState


def test_agent_state_accepts_partial_keys() -> None:
    s: AgentState = {"query": "x", "intent": "search"}
    assert s["query"] == "x"


def test_agent_state_supports_full_shape() -> None:
    s: AgentState = {
        "query": "x",
        "intent": "search",
        "agent_response": "ok",
        "validated": True,
        "attempt_count": 0,
        "context": {},
        "request_id": "r1",
    }
    assert s["validated"] is True
