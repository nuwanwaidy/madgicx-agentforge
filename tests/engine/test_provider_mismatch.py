"""Tests proving the provider-mismatch bug fix has matured through A3.

Post-A3 contract
----------------
All agent and per-pattern templates that instantiate an LLM now do so via
``get_chat_model(provider, model, ...)`` from ``backend.llm.factory``.
There are no direct ``langchain_openai`` / ``langchain_anthropic`` imports
in the rendered output. The provider is driven by ``AgentConfig.llm_provider``
(per-agent) or ``WorkflowConfig.router_llm_provider`` / ``PlannerConfig.llm_provider``
(workflow nodes) — never inferred from the model string.

The A1 transitional helper ``_derive_provider_from_model`` and the
``derived_provider`` context key have been removed in A3.
"""
from __future__ import annotations

import ast

import pytest

from agentforge.engine.renderer import TemplateRenderer
from agentforge.schema.models import ProjectConfig


_CLAUDE_MODEL = "claude-3-5-sonnet-20241022"

# (pattern, render_key)
_TEMPLATE_CASES = [
    pytest.param("orchestrator", "backend/agents/search_agent.py", id="agent.py.j2"),
    pytest.param("react", "backend/agents/search_agent.py", id="patterns/react/agent.py.j2"),
    pytest.param("react", "backend/graph/graph_agent.py", id="patterns/react/graph_agent.py.j2"),
]


def _make_config(
    pattern: str,
    llm_model: str = _CLAUDE_MODEL,
    llm_provider: str = "anthropic",
) -> ProjectConfig:
    base: dict = {
        "metadata": {
            "name": "mismatch_test_project",
            "description": "Provider mismatch bug test",
            "python_version": "3.11",
            "author": "Test Author",
            "email": "test@example.com",
        },
        "agents": [
            {
                "key": "search",
                "class_name": "SearchAgent",
                "llm_provider": llm_provider,
                "llm_model": llm_model,
                "system_prompt": "You are a helpful assistant.",
                "tools": [
                    {"name": "web_search", "description": "Search the web for information"}
                ],
                "needs_validation": False,
            }
        ],
        "database": {"backend": "postgres", "tables": []},
        "workflow": {
            "default_intent": "search",
            "enable_feedback_loop": True,
            "enable_validation_node": True,
        },
    }

    if pattern == "react":
        base["pattern"] = "react"
        base["entry"] = {"type": "intent_router"}
        base["react"] = {"max_steps": 5, "tool_choice": "auto", "temperature": 0.0}

    return ProjectConfig.model_validate(base)


def _render_dict(config: ProjectConfig) -> dict[str, str]:
    return {str(path): content for path, content in TemplateRenderer().render_all(config)}


@pytest.mark.parametrize("pattern,render_key", _TEMPLATE_CASES)
def test_templates_use_factory_for_claude(pattern: str, render_key: str) -> None:
    """Templates must call the factory and never import provider classes directly."""
    config = _make_config(pattern, llm_provider="anthropic", llm_model=_CLAUDE_MODEL)
    files = _render_dict(config)

    assert render_key in files, f"Expected rendered key {render_key!r}"
    source = files[render_key]

    assert "from backend.llm.factory import get_chat_model" in source, (
        f"{render_key}: expected factory import."
    )
    assert "from langchain_openai" not in source, (
        f"{render_key}: rendered output still imports ChatOpenAI directly."
    )
    assert "from langchain_anthropic" not in source, (
        f"{render_key}: rendered output still imports ChatAnthropic directly."
    )
    ast.parse(source)


@pytest.mark.parametrize("pattern,render_key", _TEMPLATE_CASES)
def test_templates_use_factory_for_openai(pattern: str, render_key: str) -> None:
    """Backward-compat: gpt-* + openai still routes through the factory (no class import)."""
    config = _make_config(pattern, llm_provider="openai", llm_model="gpt-4o-mini")
    files = _render_dict(config)

    assert render_key in files
    source = files[render_key]

    assert "from backend.llm.factory import get_chat_model" in source
    assert "from langchain_openai" not in source
    assert "from langchain_anthropic" not in source
    ast.parse(source)
