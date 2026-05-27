"""Tests for agentforge_runtime.agents.base_agent."""
from typing import Any, Dict

import pytest

from agentforge_runtime.agents.base_agent import BaseAgent


def test_base_agent_is_abstract() -> None:
    with pytest.raises(TypeError):
        BaseAgent()  # type: ignore[abstract]


def test_concrete_subclass_works() -> None:
    class Concrete(BaseAgent):
        @property
        def name(self) -> str:
            return "concrete"

        def run(self, query: str) -> Dict[str, Any]:
            return {"success": True, "output": query, "error": None}

    a = Concrete()
    assert a.name == "concrete"
    assert a.needs_validation is False
    assert a.run("hi") == {"success": True, "output": "hi", "error": None}


def test_required_return_keys_constant() -> None:
    assert BaseAgent.REQUIRED_RETURN_KEYS == {"success", "output", "error"}
    assert BaseAgent.EXTRA_RETURN_KEYS == set()
