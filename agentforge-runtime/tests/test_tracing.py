"""Tests for the tracing wrapper (Langfuse-optional)."""
from __future__ import annotations

import pytest

from agentforge_runtime.observability import RequestContext
from agentforge_runtime.observability.tracing import make_traced_runner


class _StubWorkflow:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def invoke(self, initial_state: dict) -> dict:
        self.calls.append(initial_state)
        return {"ok": True, "echo": initial_state["query"]}


@pytest.fixture(autouse=True)
def _reset_context():
    yield
    RequestContext.clear()


def test_traced_runner_invokes_workflow_and_returns_result() -> None:
    wf = _StubWorkflow()
    runner = make_traced_runner(lambda: wf, project_name="test_proj")
    result = runner("hello")
    assert result == {"ok": True, "echo": "hello"}
    assert wf.calls == [{"query": "hello"}]


def test_traced_runner_propagates_request_id_to_context() -> None:
    wf = _StubWorkflow()
    runner = make_traced_runner(lambda: wf, project_name="test_proj")
    runner("hi")
    # request_id was generated during the run; available on the context.
    assert RequestContext.get_request_id()
