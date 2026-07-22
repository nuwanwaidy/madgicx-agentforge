"""Contract: the capability a provider advertises is one extract_usage can surface.

test_usage.py proves extract_usage reads a shape; test_capability_flags.py proves
the flag values. This ties them together — the promise a capability flag makes
(this provider reports reasoning / cache tokens) must be fulfillable by the usage
path a consumer will actually call. It also documents the real wire shapes the
langchain_* integrations emit, so a consumer can rely on them without a live call.
"""
from langchain_core.messages import AIMessage

from agentforge_runtime.llm.factory import get_capabilities
from agentforge_runtime.llm.usage import extract_usage

# The usage_metadata shape ChatAnthropic emits when thinking= is enabled and a
# cache_control block is present: reasoning output tokens + cache creation/read
# input tokens (langchain_core.messages.ai.UsageMetadata).
#
# CAUTION — this literal is hand-written, so it proves what extract_usage does with a
# shape, NOT that the integration emits it. It previously claimed to be "verified
# against 0.3.x" and was not: no released langchain-anthropic populates
# output_token_details at all, so the `reasoning` key below only reaches production
# via the shim in llm/_anthropic_usage.py. test_anthropic_usage_shim.py builds this
# shape through the real integration and is the test that actually pins it.
_ANTHROPIC_USAGE = {
    "input_tokens": 1200,
    "output_tokens": 300,
    "total_tokens": 1500,
    "input_token_details": {"cache_creation": 800, "cache_read": 400},
    "output_token_details": {"reasoning": 90},
}

# The shape ChatOpenAI emits with a reasoning model (reasoning= / use_responses_api):
# reasoning output tokens, and no caller-controlled cache detail.
_OPENAI_USAGE = {
    "input_tokens": 500,
    "output_tokens": 700,
    "total_tokens": 1200,
    "output_token_details": {"reasoning": 512},
}


def test_anthropic_capability_is_backed_by_the_usage_path() -> None:
    caps = get_capabilities("anthropic")
    assert caps.supports_reasoning and caps.supports_prompt_caching

    usage = extract_usage(AIMessage(content="x", usage_metadata=_ANTHROPIC_USAGE))

    # Reasoning is advertised -> reasoning tokens surface.
    assert usage.reasoning_output_tokens == 90
    # Caller-controlled caching is advertised -> both cache counts surface.
    assert usage.cache_creation_input_tokens == 800
    assert usage.cache_read_input_tokens == 400


def test_openai_reasoning_capability_is_backed_by_the_usage_path() -> None:
    caps = get_capabilities("openai")
    assert caps.supports_reasoning
    assert not caps.supports_prompt_caching  # implicit caching, not caller-controlled

    usage = extract_usage(AIMessage(content="x", usage_metadata=_OPENAI_USAGE))

    assert usage.reasoning_output_tokens == 512
    # No caller-controlled caching advertised; extractor reports zero cache tokens.
    assert usage.cache_creation_input_tokens == 0
    assert usage.cache_read_input_tokens == 0


def test_ollama_advertises_nothing_and_reports_nothing() -> None:
    caps = get_capabilities("ollama")
    assert not caps.supports_reasoning and not caps.supports_prompt_caching

    usage = extract_usage(
        AIMessage(
            content="x",
            usage_metadata={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
        )
    )
    assert usage.reasoning_output_tokens == 0
    assert usage.cache_creation_input_tokens == 0
    assert usage.cache_read_input_tokens == 0
