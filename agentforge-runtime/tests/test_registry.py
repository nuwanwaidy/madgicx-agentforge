"""Tests for agentforge_runtime.agents.registry."""
from typing import Any, Dict

import pytest

from agentforge_runtime.agents.base_agent import BaseAgent
from agentforge_runtime.agents.registry import AgentRegistry


class _DummyAgent(BaseAgent):
    @property
    def name(self) -> str:
        return "dummy"

    def run(self, query: str) -> Dict[str, Any]:
        return {"success": True, "output": query, "error": None}


@pytest.fixture(autouse=True)
def _reset_registry():
    saved = dict(AgentRegistry._registry)
    AgentRegistry._registry.clear()
    yield
    AgentRegistry._registry.clear()
    AgentRegistry._registry.update(saved)


def test_register_and_get() -> None:
    AgentRegistry.register("dummy")(_DummyAgent)
    assert AgentRegistry.get("dummy") is _DummyAgent


def test_create_returns_instance() -> None:
    AgentRegistry.register("dummy")(_DummyAgent)
    inst = AgentRegistry.create("dummy")
    assert isinstance(inst, _DummyAgent)


def test_get_unknown_raises() -> None:
    with pytest.raises(ValueError, match="not found"):
        AgentRegistry.get("nope")


def test_get_all_keys() -> None:
    AgentRegistry.register("dummy")(_DummyAgent)
    assert AgentRegistry.get_all_keys() == ["dummy"]


def test_decorator_returns_class_unchanged() -> None:
    out = AgentRegistry.register("dummy")(_DummyAgent)
    assert out is _DummyAgent
