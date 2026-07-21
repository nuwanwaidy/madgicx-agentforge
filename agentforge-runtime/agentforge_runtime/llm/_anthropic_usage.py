"""Compensate for `langchain-anthropic` dropping Anthropic's reasoning-token count.

**The gap.** Anthropic's API reports how many output tokens were spent on internal
reasoning: `Usage.output_tokens_details.thinking_tokens` on a complete response, and
`MessageDeltaUsage.output_tokens_details.thinking_tokens` on the streaming path.
`langchain_anthropic.chat_models._create_usage_metadata` — the single function both
paths call — builds its `UsageMetadata` with `input_token_details` only. It never
constructs `output_token_details`, so the count is discarded in transit.

Verified by probing the installed packages (not documentation) on 2026-07-21:
`langchain-anthropic` 0.3.22 and 1.4.8 (the current latest) are both affected, against
`anthropic` 0.105.2 and 0.117.0. No released version populates the key, so no pin bump
fixes this — and 0.3.22 is the last 0.3.x, the ceiling imposed by our
`langchain-core>=0.3.0,<0.4.0` pin.

**Why it is silent.** `langchain_core.messages.ai.OutputTokenDetails` is a
`total=False` TypedDict ("Does not need to have all keys"), so an omitted
`output_token_details` is schema-legal. Nothing raises; `extract_usage` reads a missing
key defensively and returns 0. A turn that reasoned heavily is indistinguishable from
one that did not reason at all.

**Why here.** The value survives nowhere else on the message — on the streaming path
`response_metadata` carries only `stop_reason`, `stop_sequence` and
`context_management` — so a consumer cannot recover it after the fact. The only seam
is `_create_usage_metadata` itself. Both call sites resolve it as a module global at
call time, so replacing the module attribute intercepts streaming and non-streaming
alike.

**Removing this.** `test_anthropic_usage_shim.py` fails loudly if upstream renames the
symbol or starts populating the key. The second is the signal to delete this module:
the shim defers to any `reasoning` value upstream provides, so a fixed upstream is
never overwritten, but carrying a patch against a private symbol we no longer need is
not something to do silently.
"""
from __future__ import annotations

import functools
import warnings
from typing import Any, Callable

# The private upstream symbol this module wraps. Named here so the guard test and the
# failure message agree on one spelling.
UPSTREAM_MODULE = "langchain_anthropic.chat_models"
UPSTREAM_FUNCTION = "_create_usage_metadata"

# Marker set on the wrapper so a second install is a no-op rather than a double-wrap.
_SHIM_MARKER = "_agentforge_reasoning_shim"


def reasoning_tokens_from(anthropic_usage: Any) -> int | None:
    """Return the reasoning-token count Anthropic reported, or None if absent.

    Reads `output_tokens_details.thinking_tokens` — present on both `Usage` (complete
    response) and `MessageDeltaUsage` (streaming). Returns None when the provider
    reported no breakdown at all, which is the normal case for a non-reasoning turn and
    must stay distinct from a reported zero.
    """
    details = getattr(anthropic_usage, "output_tokens_details", None)
    if details is None:
        return None
    thinking = getattr(details, "thinking_tokens", None)
    return thinking if isinstance(thinking, int) else None


def _wrap(original: Callable[..., dict]) -> Callable[..., dict]:
    """Return `original` with the reasoning count added to its result."""

    @functools.wraps(original)
    def with_reasoning_tokens(anthropic_usage: Any) -> dict:
        usage = original(anthropic_usage)

        thinking = reasoning_tokens_from(anthropic_usage)
        if thinking is None:
            return usage

        details = dict(usage.get("output_token_details") or {})
        # Defer to upstream if it ever starts populating this itself.
        details.setdefault("reasoning", thinking)
        usage["output_token_details"] = details
        return usage

    setattr(with_reasoning_tokens, _SHIM_MARKER, True)
    return with_reasoning_tokens


def install() -> bool:
    """Install the shim into `langchain_anthropic`; return whether it is active.

    Idempotent — installing repeatedly leaves exactly one wrapper in place.

    Returns False (with a warning) rather than raising when `langchain_anthropic` is
    absent or its private symbol has moved. Reasoning-token telemetry is observability:
    losing it must not stop a model being constructed, and so must not stop a user's
    conversation. The loud failure belongs in the test suite, which asserts the symbol
    exists — not in a production request path.
    """
    try:
        from langchain_anthropic import chat_models
    except ImportError:  # pragma: no cover - provider not installed
        return False

    original = getattr(chat_models, UPSTREAM_FUNCTION, None)
    if original is None:
        warnings.warn(
            f"{UPSTREAM_MODULE}.{UPSTREAM_FUNCTION} not found; Anthropic "
            "reasoning-token counts will report 0. The upstream internal this "
            "compensates for has moved — see agentforge_runtime/llm/_anthropic_usage.py.",
            RuntimeWarning,
            stacklevel=2,
        )
        return False

    if getattr(original, _SHIM_MARKER, False):
        return True

    setattr(chat_models, UPSTREAM_FUNCTION, _wrap(original))
    return True
