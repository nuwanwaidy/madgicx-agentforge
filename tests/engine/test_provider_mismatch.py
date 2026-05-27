"""Tests that prove the ChatAnthropic provider routing fix (TODO-A1.2).

Fix summary
-----------
``agentforge/templates/agent.py.j2`` and ``patterns/react/agent.py.j2``
previously imported ``ChatOpenAI`` unconditionally.  After A1.2, each
per-agent template branches on the computed ``derived_provider`` field
(injected by the engine from the model string prefix):

- Model starts with ``claude-`` → ``ChatAnthropic`` (``langchain_anthropic``)
- All other models                → ``ChatOpenAI``  (``langchain_openai``)

``patterns/react/graph_agent.py.j2`` is a static (one-per-project) template
that was also affected by A1.2 via a project-level ``used_providers`` branch.
That branch has been removed in TODO-A2.6b: the template now calls
``get_chat_model(provider, model, ...)`` from ``backend.llm.factory`` so the
correct LangChain class is resolved at runtime, not at scaffold time.  This
lets mixed-provider projects work correctly.

Test structure
--------------
``test_fix_claude_model_uses_chatanthropic``
    Parametrized over all 3 affected templates.  Asserts that rendering a
    config with a Claude model produces correct provider routing.

    - For per-agent templates (agent.py.j2, react/agent.py.j2): asserts
      ``ChatAnthropic`` import and no ``langchain_openai`` import.
    - For graph_agent.py.j2: asserts ``get_chat_model`` factory import and
      NO direct ``ChatAnthropic`` / ``ChatOpenAI`` imports (provider is
      resolved at runtime via the factory).

``test_backward_compat_gpt_model_uses_chatopenai``
    Same structure for GPT models.

    - For per-agent templates: asserts ``ChatOpenAI`` import.
    - For graph_agent.py.j2: asserts ``get_chat_model`` factory import and
      no direct class imports (same as Claude case — factory handles both).
"""
from __future__ import annotations

import ast

import pytest

from agentforge.engine.renderer import TemplateRenderer
from agentforge.schema.models import ProjectConfig


# ── Constants ─────────────────────────────────────────────────────────────────

_CLAUDE_MODEL = "claude-3-5-sonnet-20241022"

# (pattern, render_key, model_str_appears_in_output)
# graph_agent.py.j2 receives model as a function arg, so the Claude string
# is not baked into the rendered source; only the import is relevant there.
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


def _make_config(pattern: str, llm_model: str = _CLAUDE_MODEL) -> ProjectConfig:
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


def _is_graph_agent_case(render_key: str) -> bool:
    """Return True when the parametrized case targets graph_agent.py.j2."""
    return render_key == "backend/graph/graph_agent.py"


# ── Fix-proving tests ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("pattern,render_key,model_str_in_output", _TEMPLATE_CASES)
def test_fix_claude_model_uses_chatanthropic(
    pattern: str,
    render_key: str,
    model_str_in_output: bool,
) -> None:
    """Fix: when llm_model is a Claude model, templates must use correct provider.

    Per-agent templates (agent.py.j2, react/agent.py.j2):
    - rendered source does NOT import from langchain_openai
    - rendered source DOES import from langchain_anthropic
    - rendered source DOES contain ChatAnthropic
    - rendered source is syntactically valid Python

    graph_agent.py.j2 (static, factory-based after A2.6b):
    - rendered source imports get_chat_model from backend.llm.factory
    - rendered source does NOT import ChatOpenAI or ChatAnthropic directly
    - rendered source is syntactically valid Python
    """
    config = _make_config(pattern)
    files = _render_dict(config)

    assert render_key in files, (
        f"Expected rendered key {render_key!r} for pattern={pattern!r}"
    )
    source = files[render_key]

    if _is_graph_agent_case(render_key):
        assert "from backend.llm.factory import get_chat_model" in source, (
            f"{render_key}: expected 'from backend.llm.factory import get_chat_model' "
            f"but it is absent — factory migration (A2.6b) not applied."
        )
        assert "from langchain_openai" not in source, (
            f"{render_key}: rendered output still imports from langchain_openai directly "
            f"— should be delegated to the factory."
        )
        assert "from langchain_anthropic" not in source, (
            f"{render_key}: rendered output still imports from langchain_anthropic directly "
            f"— should be delegated to the factory."
        )
    else:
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

    Per-agent templates (agent.py.j2, react/agent.py.j2):
    The A1.2 derivation only flips to ChatAnthropic for ``claude-`` prefix.
    Every other model (including the existing gpt-4o default) must continue
    to use ChatOpenAI — no behavior change for openai users.

    graph_agent.py.j2 (static, factory-based after A2.6b):
    The factory handles provider routing at runtime. The rendered source
    uses get_chat_model regardless of the model string — no direct class
    imports regardless of whether the model is GPT or Claude.
    """
    config = _make_config(pattern, llm_model="gpt-4o-mini")
    files = _render_dict(config)

    assert render_key in files
    source = files[render_key]

    if _is_graph_agent_case(render_key):
        assert "from backend.llm.factory import get_chat_model" in source, (
            f"{render_key}: expected 'from backend.llm.factory import get_chat_model' "
            f"but it is absent — factory migration (A2.6b) not applied."
        )
        assert "from langchain_openai" not in source, (
            f"{render_key}: rendered output still imports from langchain_openai directly "
            f"— should be delegated to the factory."
        )
        assert "from langchain_anthropic" not in source, (
            f"{render_key}: rendered output still imports from langchain_anthropic directly "
            f"— should be delegated to the factory."
        )
    else:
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
