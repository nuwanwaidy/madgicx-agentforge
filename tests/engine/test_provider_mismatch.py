"""Tests that prove the ChatAnthropic provider routing fix (TODO-A1.2).

Fix summary
-----------
``agentforge/templates/agent.py.j2``, ``patterns/react/agent.py.j2``, and
``patterns/react/graph_agent.py.j2`` previously imported ``ChatOpenAI``
unconditionally.  After A1.2, each template branches on the computed
``derived_provider`` field (injected by the engine from the model string prefix):

- Model starts with ``claude-`` → ``ChatAnthropic`` (``langchain_anthropic``)
- All other models                → ``ChatOpenAI``  (``langchain_openai``)

Test structure
--------------
``test_fix_claude_model_uses_chatanthropic``
    Parametrized over all 3 affected templates.  Asserts that rendering a
    config with a Claude model produces output that imports from
    ``langchain_anthropic``, uses ``ChatAnthropic``, and omits
    ``from langchain_openai``.  Must PASS after A1.2.
"""
from __future__ import annotations

import ast

import pytest

from agentforge.engine.renderer import TemplateRenderer
from agentforge.schema.models import LLMModel, ProjectConfig


# ── Constants ─────────────────────────────────────────────────────────────────

_CLAUDE_MODEL = LLMModel.CLAUDE_3_5

# (pattern, render_key, model_str_appears_in_output)
# graph_agent.py.j2 receives model as a function arg, so the Claude string
# is not baked into the rendered source; only the import is wrong there.
_TEMPLATE_CASES = [
    pytest.param(
        "orchestrator",
        "backend/agents/search_agent.py",
        True,
        id="agent.py.j2",
    ),
    pytest.param(
        "react",
        "backend/agents/search_agent.py",
        True,
        id="patterns/react/agent.py.j2",
    ),
    pytest.param(
        "react",
        "backend/graph/graph_agent.py",
        False,
        id="patterns/react/graph_agent.py.j2",
    ),
]


# ── Helpers ───────────────────────────────────────────────────────────────────


def _make_config(pattern: str, llm_model: str = _CLAUDE_MODEL.value) -> ProjectConfig:
    """Build a minimal ProjectConfig using the given model for the search agent."""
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
                "llm_model": llm_model,
                "system_prompt": "You are a helpful assistant.",
                "tools": [
                    {
                        "name": "web_search",
                        "description": "Search the web for information",
                    }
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
    """Return render_all output as a dict keyed by str(path)."""
    return {str(path): content for path, content in TemplateRenderer().render_all(config)}


# ── Fix-proving tests ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("pattern,render_key,model_str_in_output", _TEMPLATE_CASES)
def test_fix_claude_model_uses_chatanthropic(
    pattern: str,
    render_key: str,
    model_str_in_output: bool,
) -> None:
    """Fix: when llm_model is a Claude model, templates must use ChatAnthropic.

    Assertions (all must hold after the A1.2 fix):
    - rendered source does NOT import from langchain_openai
    - rendered source DOES import from langchain_anthropic
    - rendered source DOES contain ChatAnthropic
    - rendered source is syntactically valid Python
    """
    config = _make_config(pattern)
    files = _render_dict(config)

    assert render_key in files, (
        f"Expected rendered key {render_key!r} for pattern={pattern!r}"
    )
    source = files[render_key]

    assert "from langchain_openai" not in source, (
        f"{render_key}: rendered output still imports from langchain_openai "
        f"for a Claude model — the provider-routing fix is not applied."
    )
    assert "from langchain_anthropic" in source, (
        f"{render_key}: expected 'from langchain_anthropic' import for Claude model "
        f"but it is absent."
    )
    assert "ChatAnthropic" in source, (
        f"{render_key}: expected 'ChatAnthropic' class for Claude model but it is absent."
    )
    ast.parse(source)


# ── Backward-compat tests (GPT models still route to ChatOpenAI) ──────────────


@pytest.mark.parametrize("pattern,render_key,model_str_in_output", _TEMPLATE_CASES)
def test_backward_compat_gpt_model_uses_chatopenai(
    pattern: str,
    render_key: str,
    model_str_in_output: bool,
) -> None:
    """Backward-compat: gpt-* models still route to ChatOpenAI after the fix.

    The A1.2 derivation only flips to ChatAnthropic for ``claude-`` prefix.
    Every other model (including the existing gpt-4o default) must continue
    to use ChatOpenAI — no behavior change for openai users.
    """
    config = _make_config(pattern, llm_model=LLMModel.GPT4O_MINI.value)
    files = _render_dict(config)

    assert render_key in files
    source = files[render_key]

    assert "from langchain_openai" in source, (
        f"{render_key}: expected 'from langchain_openai' for gpt-4o-mini but it is absent."
    )
    assert "ChatOpenAI" in source, (
        f"{render_key}: expected 'ChatOpenAI' class for gpt-4o-mini but it is absent."
    )
    assert "from langchain_anthropic" not in source, (
        f"{render_key}: rendered output incorrectly imports langchain_anthropic for a GPT model."
    )
    ast.parse(source)
