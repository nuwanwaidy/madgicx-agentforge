"""Normalized, provider-neutral token-usage extraction.

LangChain surfaces per-response token usage on ``AIMessage.usage_metadata``
(a ``langchain_core.messages.ai.UsageMetadata`` dict). The cache and reasoning
counts an agentic consumer cares about live in the nested ``input_token_details``
and ``output_token_details``, whose presence varies by provider (Anthropic
reports cache tokens, OpenAI reports reasoning tokens, Ollama reports neither).

Anthropic reports reasoning tokens too, but ``langchain-anthropic`` discards them
on every released version; ``llm/_anthropic_usage.py`` restores them when an
Anthropic model is built, so ``reasoning_output_tokens`` is meaningful there.

``NormalizedUsage`` flattens that subset into one stable shape, and
``extract_usage`` reads it defensively — absent or partial metadata yields a
zero-filled record, never an error, so callers never have to guard the shape.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from langchain_core.messages import AIMessage


@dataclass(frozen=True)
class NormalizedUsage:
    """Provider-neutral token usage for a single LLM response.

    Every field defaults to 0, so a response that omits usage metadata — or a
    provider that does not report a given detail — produces a valid record
    rather than ``None``. ``cache_*`` are populated for providers with
    caller-controlled or automatic prompt caching (e.g. Anthropic
    ``cache_control``); ``reasoning_output_tokens`` for providers that report
    reasoning/thinking token counts (e.g. Anthropic extended thinking, OpenAI
    reasoning). Unreported details stay 0.
    """

    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0
    reasoning_output_tokens: int = 0


def extract_usage(message: "AIMessage") -> NormalizedUsage:
    """Extract a :class:`NormalizedUsage` from a LangChain ``AIMessage``.

    Reads ``message.usage_metadata`` (populated by the ``langchain_*`` provider
    integrations). Cache tokens come from
    ``input_token_details.{cache_creation,cache_read}`` and reasoning tokens
    from ``output_token_details.reasoning``, matching the installed
    ``langchain_core.messages.ai.UsageMetadata`` structure.

    Returns a zero-filled ``NormalizedUsage`` when ``usage_metadata`` is absent,
    ``None``, or partial — extraction never raises on shape. Accessed via
    ``getattr`` so a non-``AIMessage`` (or an older message without the
    attribute) degrades to zeros rather than an ``AttributeError``.
    """
    usage = getattr(message, "usage_metadata", None)
    if not usage:
        return NormalizedUsage()

    input_details = usage.get("input_token_details") or {}
    output_details = usage.get("output_token_details") or {}

    return NormalizedUsage(
        input_tokens=usage.get("input_tokens") or 0,
        output_tokens=usage.get("output_tokens") or 0,
        total_tokens=usage.get("total_tokens") or 0,
        cache_creation_input_tokens=input_details.get("cache_creation") or 0,
        cache_read_input_tokens=input_details.get("cache_read") or 0,
        reasoning_output_tokens=output_details.get("reasoning") or 0,
    )
