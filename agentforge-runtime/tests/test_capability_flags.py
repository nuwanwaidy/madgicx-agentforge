"""Pins the reasoning / prompt-caching capability truth table on the RUNTIME factory.

The provider-metadata sync test guards template <-> providers_meta. The runtime
factory.py is a separate manual mirror with no sync test, and it is the module
consumers actually import, so its per-provider flag values are pinned here.
"""
import pytest

from agentforge_runtime.llm.factory import Capabilities, get_capabilities

# (provider, supports_reasoning, supports_prompt_caching)
_TRUTH_TABLE = [
    ("anthropic", True, True),
    ("openai", True, False),
    ("google", True, False),
    ("ollama", False, False),
]


@pytest.mark.parametrize("provider, reasoning, caching", _TRUTH_TABLE)
def test_reasoning_and_caching_flags(provider: str, reasoning: bool, caching: bool) -> None:
    caps = get_capabilities(provider)
    assert caps.supports_reasoning is reasoning, f"{provider}.supports_reasoning"
    assert caps.supports_prompt_caching is caching, f"{provider}.supports_prompt_caching"


def test_new_flags_default_false() -> None:
    # An unconfigured provider (bare Capabilities) must not accidentally claim support.
    caps = Capabilities()
    assert caps.supports_reasoning is False
    assert caps.supports_prompt_caching is False


def test_only_anthropic_advertises_caller_controlled_caching() -> None:
    # Guards the design decision: prompt_caching means CALLER-controlled markers.
    # OpenAI/Google cache without caller control, so they stay False.
    caching_providers = [p for p, _, c in _TRUTH_TABLE if c] + [
        p for p in ("anthropic", "openai", "google", "ollama")
        if get_capabilities(p).supports_prompt_caching
    ]
    assert set(caching_providers) == {"anthropic"}
