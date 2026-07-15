"""Tests for NormalizedUsage + extract_usage.

Uses synthetic AIMessage objects with hand-crafted usage_metadata dicts matching
the installed langchain_core.messages.ai.UsageMetadata shape. No live API calls.
"""
from langchain_core.messages import AIMessage

from agentforge_runtime.llm.usage import NormalizedUsage, extract_usage


def _msg(usage_metadata):
    return AIMessage(content="x", usage_metadata=usage_metadata)


def test_anthropic_shape_with_cache_and_reasoning() -> None:
    # Anthropic reports cache creation/read (input) and thinking (reasoning) tokens.
    msg = _msg(
        {
            "input_tokens": 100,
            "output_tokens": 40,
            "total_tokens": 140,
            "input_token_details": {"cache_creation": 30, "cache_read": 20},
            "output_token_details": {"reasoning": 15},
        }
    )
    usage = extract_usage(msg)
    assert usage == NormalizedUsage(
        input_tokens=100,
        output_tokens=40,
        total_tokens=140,
        cache_creation_input_tokens=30,
        cache_read_input_tokens=20,
        reasoning_output_tokens=15,
    )


def test_openai_shape_reasoning_only() -> None:
    # OpenAI reasoning models report reasoning tokens but no caller cache details.
    msg = _msg(
        {
            "input_tokens": 50,
            "output_tokens": 200,
            "total_tokens": 250,
            "output_token_details": {"reasoning": 120},
        }
    )
    usage = extract_usage(msg)
    assert usage.reasoning_output_tokens == 120
    assert usage.cache_creation_input_tokens == 0
    assert usage.cache_read_input_tokens == 0
    assert usage.input_tokens == 50
    assert usage.output_tokens == 200


def test_plain_usage_no_details() -> None:
    msg = _msg({"input_tokens": 10, "output_tokens": 5, "total_tokens": 15})
    usage = extract_usage(msg)
    assert usage == NormalizedUsage(input_tokens=10, output_tokens=5, total_tokens=15)


def test_missing_usage_metadata_yields_zeros() -> None:
    # A message with no usage_metadata must degrade to zeros, never raise.
    msg = AIMessage(content="no usage here")
    assert extract_usage(msg) == NormalizedUsage()


def test_partial_details_do_not_raise() -> None:
    # Only cache_read present; cache_creation and reasoning absent -> 0, not error.
    msg = _msg(
        {
            "input_tokens": 8,
            "output_tokens": 2,
            "total_tokens": 10,
            "input_token_details": {"cache_read": 4},
        }
    )
    usage = extract_usage(msg)
    assert usage.cache_read_input_tokens == 4
    assert usage.cache_creation_input_tokens == 0
    assert usage.reasoning_output_tokens == 0


def test_non_message_input_degrades_to_zeros() -> None:
    # Duck-typed: anything without usage_metadata yields zeros rather than raising.
    class NoUsage:
        pass

    # Intentionally not an AIMessage — extract_usage must degrade, not raise.
    assert extract_usage(NoUsage()) == NormalizedUsage()  # type: ignore[arg-type]


def test_normalized_usage_is_frozen() -> None:
    usage = NormalizedUsage(input_tokens=1)
    try:
        usage.input_tokens = 2  # type: ignore[misc]
    except Exception as exc:  # frozen dataclass raises FrozenInstanceError
        assert "cannot assign" in str(exc) or exc.__class__.__name__ == "FrozenInstanceError"
    else:
        raise AssertionError("NormalizedUsage should be immutable (frozen)")
