"""Multi-provider conditional emission tests for Branch A4.

Verifies that requirements.txt, pyproject.toml, settings.py, and .env only
declare provider-specific deps / fields / env vars for providers actually
used by the project (computed from each agent's llm_provider plus the
workflow's router_llm_provider).
"""
from __future__ import annotations

import ast
import warnings

import pytest

from agentforge.engine.renderer import TemplateRenderer
from agentforge.schema.models import ProjectConfig


def _make_config(*, agent_provider: str, agent_model: str, router_provider: str) -> ProjectConfig:
    base = {
        "metadata": {
            "name": "multi_provider_test",
            "description": "A4 multi-provider conditional emission",
            "python_version": "3.11",
            "author": "Test",
            "email": "t@example.com",
        },
        "enable_settings_module": True,
        "agents": [
            {
                "key": "search",
                "class_name": "SearchAgent",
                "llm_provider": agent_provider,
                "llm_model": agent_model,
                "system_prompt": "x",
                "tools": [],
                "needs_validation": False,
            }
        ],
        "database": {"backend": "postgres", "tables": []},
        "workflow": {
            "default_intent": "search",
            "router_llm_provider": router_provider,
            "router_llm_model": "gpt-4o-mini" if router_provider == "openai" else "claude-3-haiku-20240307",
        },
    }
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        return ProjectConfig.model_validate(base)


def _render(config: ProjectConfig) -> dict[str, str]:
    return {str(p): c for p, c in TemplateRenderer().render_all(config)}


# ── requirements.txt ──────────────────────────────────────────────────────────

def test_requirements_openai_only_has_no_anthropic() -> None:
    files = _render(_make_config(agent_provider="openai", agent_model="gpt-4o", router_provider="openai"))
    req = files["requirements.txt"]
    assert "langchain-openai>=0.1.0" in req
    assert "openai>=1.12.0" in req
    assert "langchain-anthropic" not in req


def test_requirements_anthropic_only_has_no_openai() -> None:
    files = _render(_make_config(
        agent_provider="anthropic", agent_model="claude-3-5-sonnet-20241022",
        router_provider="anthropic",
    ))
    req = files["requirements.txt"]
    assert "langchain-anthropic>=0.1.0,<0.4.0" in req
    assert "langchain-openai" not in req
    assert "openai>=1.12.0" not in req


def test_requirements_mixed_has_both() -> None:
    files = _render(_make_config(
        agent_provider="anthropic", agent_model="claude-3-5-sonnet-20241022",
        router_provider="openai",
    ))
    req = files["requirements.txt"]
    assert "langchain-openai>=0.1.0" in req
    assert "langchain-anthropic>=0.1.0,<0.4.0" in req


# ── pyproject.toml ────────────────────────────────────────────────────────────
# Note: pyproject.toml.j2 is not yet wired into the STATIC_TEMPLATE_MAP (see
# HANDOFF "Scope deferrals"). When unwired, render via the template engine
# directly to verify the iteration still works.

def test_pyproject_template_renders_provider_packages_conditionally() -> None:
    from agentforge.engine.renderer import TemplateRenderer as _R
    renderer = _R()
    config = _make_config(
        agent_provider="anthropic", agent_model="claude-3-5-sonnet-20241022",
        router_provider="anthropic",
    )
    env = renderer._get_env(config)
    ctx = renderer._build_context(config)
    pp = renderer._render(env, "pyproject.toml.j2", ctx)
    assert '"langchain-anthropic>=0.1.0,<0.4.0"' in pp
    assert '"langchain-openai' not in pp


# ── settings.py ───────────────────────────────────────────────────────────────

def test_settings_openai_only_has_only_openai_field() -> None:
    files = _render(_make_config(agent_provider="openai", agent_model="gpt-4o", router_provider="openai"))
    settings = files["backend/config/settings.py"]
    assert "openai_api_key: SecretStr" in settings
    assert "anthropic_api_key" not in settings
    ast.parse(settings)


def test_settings_anthropic_only_has_only_anthropic_field() -> None:
    files = _render(_make_config(
        agent_provider="anthropic", agent_model="claude-3-5-sonnet-20241022",
        router_provider="anthropic",
    ))
    settings = files["backend/config/settings.py"]
    assert "anthropic_api_key: SecretStr" in settings
    assert "openai_api_key" not in settings
    ast.parse(settings)


def test_settings_mixed_has_both_fields() -> None:
    files = _render(_make_config(
        agent_provider="anthropic", agent_model="claude-3-5-sonnet-20241022",
        router_provider="openai",
    ))
    settings = files["backend/config/settings.py"]
    assert "openai_api_key: SecretStr" in settings
    assert "anthropic_api_key: SecretStr" in settings
    ast.parse(settings)


# ── .env ──────────────────────────────────────────────────────────────────────

def test_env_anthropic_only_has_no_openai_key() -> None:
    files = _render(_make_config(
        agent_provider="anthropic", agent_model="claude-3-5-sonnet-20241022",
        router_provider="anthropic",
    ))
    env = files[".env.example"]
    assert "ANTHROPIC_API_KEY=" in env
    assert "OPENAI_API_KEY" not in env


def test_env_mixed_has_both_keys() -> None:
    files = _render(_make_config(
        agent_provider="anthropic", agent_model="claude-3-5-sonnet-20241022",
        router_provider="openai",
    ))
    env = files[".env.example"]
    assert "OPENAI_API_KEY=" in env
    assert "ANTHROPIC_API_KEY=" in env
