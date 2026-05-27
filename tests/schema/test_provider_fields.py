"""Schema-unit tests for the new provider fields added in TODO-A2.1.

Covers:
- Default values for llm_provider / router_llm_provider
- Unknown router provider: warns but accepts
- Known router providers: no warning
- Legacy LLMModel.FOO coercion on AgentConfig.llm_model
- Legacy LLMModel.FOO coercion on WorkflowConfig.router_llm_model
- Provider/model mismatch warns on AgentConfig
- Provider/model match produces no warning on AgentConfig

Template-render and requirements.txt behavior for router_llm_provider is
already covered in tests/test_router_provider.py — not duplicated here.
"""
from __future__ import annotations

import warnings

import pytest

from agentforge.schema.models import AgentConfig, WorkflowConfig, _LEGACY_ENUM_MAP


# ── Test 1: default llm_provider ──────────────────────────────────────────────

def test_default_llm_provider_is_openai() -> None:
    """AgentConfig.llm_provider defaults to 'openai' when not supplied."""
    config = AgentConfig(key="search", class_name="SearchAgent")
    assert config.llm_provider == "openai"


# ── Test 2: default router_llm_provider ──────────────────────────────────────

def test_default_router_llm_provider_is_openai() -> None:
    """WorkflowConfig.router_llm_provider defaults to 'openai' when not supplied."""
    config = WorkflowConfig()
    assert config.router_llm_provider == "openai"


# ── Test 3: unknown router provider warns but accepts ─────────────────────────

def test_unknown_router_provider_warns_but_accepts() -> None:
    """WorkflowConfig accepts an unknown provider but emits a UserWarning."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        # Use a matching model to avoid the mismatch validator firing;
        # we want to isolate only the unknown-provider warning here.
        config = WorkflowConfig(
            router_llm_provider="mistral",
            router_llm_model="mistral-7b",
        )

    user_warnings = [w for w in caught if issubclass(w.category, UserWarning)]
    assert len(user_warnings) == 1
    assert config.router_llm_provider == "mistral"


# ── Test 4: known router providers produce no warning ─────────────────────────

# Each tuple supplies a provider and a router_llm_model that matches it so
# the WorkflowConfig.warn_provider_model_mismatch after-validator stays silent.
_KNOWN_PROVIDER_CASES = [
    pytest.param("openai", "gpt-4o-mini", id="openai"),
    pytest.param("anthropic", "claude-3-haiku-20240307", id="anthropic"),
    pytest.param("google", "gemini-pro", id="google"),
    pytest.param("ollama", "ollama/llama3", id="ollama"),
]


@pytest.mark.parametrize("provider,model", _KNOWN_PROVIDER_CASES)
def test_known_router_provider_no_warning(provider: str, model: str) -> None:
    """Known router providers must not trigger a UserWarning."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        WorkflowConfig(router_llm_provider=provider, router_llm_model=model)

    user_warnings = [w for w in caught if issubclass(w.category, UserWarning)]
    assert user_warnings == []


# ── Test 5: legacy llm_model enum strings coerce on AgentConfig ───────────────

@pytest.mark.parametrize("legacy_str,expected", list(_LEGACY_ENUM_MAP.items()))
def test_legacy_llm_model_enum_string_coerces(legacy_str: str, expected: str) -> None:
    """AgentConfig coerces 'LLMModel.FOO' strings to plain model identifiers."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        config = AgentConfig(
            key="search",
            class_name="SearchAgent",
            llm_model=legacy_str,
        )
    assert config.llm_model == expected


# ── Test 6: legacy router_llm_model enum strings coerce on WorkflowConfig ─────

@pytest.mark.parametrize("legacy_str,expected", list(_LEGACY_ENUM_MAP.items()))
def test_legacy_router_llm_model_enum_string_coerces(legacy_str: str, expected: str) -> None:
    """WorkflowConfig coerces 'LLMModel.FOO' strings to plain model identifiers."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        config = WorkflowConfig(router_llm_model=legacy_str)
    assert config.router_llm_model == expected


# ── Test 7: provider/model mismatch warns ─────────────────────────────────────

@pytest.mark.parametrize("model,provider,expected_in_warning", [
    ("gpt-4o", "anthropic", "anthropic"),
    ("claude-3-5-sonnet-20241022", "openai", "openai"),
    ("gemini-pro", "ollama", "ollama"),
])
def test_provider_model_mismatch_warns(
    model: str, provider: str, expected_in_warning: str
) -> None:
    """AgentConfig emits a UserWarning when model prefix and provider look mismatched."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        AgentConfig(
            key="search",
            class_name="SearchAgent",
            llm_model=model,
            llm_provider=provider,
        )

    user_warnings = [w for w in caught if issubclass(w.category, UserWarning)]
    assert len(user_warnings) >= 1
    assert any(expected_in_warning in str(w.message) for w in user_warnings)


# ── Test 8: provider/model match produces no warning ─────────────────────────

@pytest.mark.parametrize("model,provider", [
    ("gpt-4o", "openai"),
    ("claude-3-5-sonnet-20241022", "anthropic"),
    ("gemini-pro", "google"),
    ("ollama/llama3", "ollama"),
])
def test_provider_model_match_no_warning(model: str, provider: str) -> None:
    """AgentConfig must not emit a UserWarning when model prefix matches provider."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        AgentConfig(
            key="search",
            class_name="SearchAgent",
            llm_model=model,
            llm_provider=provider,
        )

    user_warnings = [w for w in caught if issubclass(w.category, UserWarning)]
    assert user_warnings == []
