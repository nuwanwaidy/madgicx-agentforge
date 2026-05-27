"""Smoke tests for the LLM factory."""
import pytest

from agentforge_runtime.llm.factory import (
    EnvVar,
    get_capabilities,
    get_chat_model,
    get_provider_env_vars,
)


def test_unknown_provider_raises() -> None:
    with pytest.raises(ValueError, match="Unknown LLM provider"):
        get_chat_model("not_a_provider", "x")


def test_known_providers_have_env_vars() -> None:
    assert any(isinstance(ev, EnvVar) for ev in get_provider_env_vars("openai"))
    assert get_provider_env_vars("anthropic")[0].name == "ANTHROPIC_API_KEY"


def test_known_providers_have_capabilities() -> None:
    caps = get_capabilities("openai")
    assert caps.supports_tools is True
    assert caps.supports_structured_output is True
