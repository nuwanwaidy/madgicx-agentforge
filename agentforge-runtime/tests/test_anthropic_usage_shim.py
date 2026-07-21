"""Guards for the Anthropic reasoning-token shim (`llm/_anthropic_usage.py`).

Two of these tests exist to FAIL, and their failure is the point:

* `test_upstream_symbol_still_exists` fails if `langchain-anthropic` renames or moves
  the private function we wrap — the shim would silently stop applying otherwise.
* `test_upstream_still_drops_the_reasoning_count` fails once upstream populates
  `output_token_details` itself. That is the signal to DELETE the shim, the factory
  call site, and this file, rather than carry a patch against a private symbol
  nobody needs.

Everything else pins the shim's own behaviour. All of it runs against the real
installed `langchain_anthropic`, never a hand-built dict — the bug this compensates
for went unnoticed precisely because a test asserted a usage shape by hand instead of
obtaining it from the integration (see `test_usage_contract.py`).
"""
import pytest
from langchain_core.messages import AIMessage

from agentforge_runtime.llm._anthropic_usage import (
    UPSTREAM_FUNCTION,
    install,
    reasoning_tokens_from,
)
from agentforge_runtime.llm.usage import extract_usage

# Test-only dependency: agentforge declares no provider integrations, so the guards
# are skipped rather than failing when the provider is absent. runtime-ci installs it.
chat_models = pytest.importorskip(
    "langchain_anthropic.chat_models",
    reason="langchain-anthropic is a test-only dep; install it to run the shim guards",
)

from anthropic.types import Usage  # noqa: E402
from anthropic.types.message_delta_usage import MessageDeltaUsage  # noqa: E402
from anthropic.types.output_tokens_details import OutputTokensDetails  # noqa: E402

_SHIM_MARKER = "_agentforge_reasoning_shim"


def _pristine(fn):
    """Return the unshimmed upstream function, however many times it was wrapped.

    Another test (or an earlier `get_chat_model("anthropic", ...)`) may have installed
    the shim already, since it mutates module state. `functools.wraps` records the
    original on `__wrapped__`, so the true upstream behaviour stays recoverable
    regardless of test ordering.
    """
    while getattr(fn, _SHIM_MARKER, False):
        fn = fn.__wrapped__
    return fn


@pytest.fixture
def upstream():
    """Restore `langchain_anthropic`'s module state after each test."""
    saved = getattr(chat_models, UPSTREAM_FUNCTION)
    yield chat_models
    setattr(chat_models, UPSTREAM_FUNCTION, saved)


def _usage(thinking=None, **kwargs):
    """A complete-response Usage, optionally carrying a reasoning breakdown."""
    details = None if thinking is None else OutputTokensDetails(thinking_tokens=thinking)
    kwargs.setdefault("input_tokens", 100)
    kwargs.setdefault("output_tokens", 50)
    return Usage(output_tokens_details=details, **kwargs)


def _delta_usage(thinking=None, **kwargs):
    """A streaming (message_delta) usage — the path chat surfaces actually take."""
    details = None if thinking is None else OutputTokensDetails(thinking_tokens=thinking)
    kwargs.setdefault("output_tokens", 50)
    return MessageDeltaUsage(output_tokens_details=details, **kwargs)


# ── Guards: delete the shim when these fail ──────────────────────────────────


def test_upstream_symbol_still_exists():
    """The private function the shim wraps must still be there to wrap."""
    original = getattr(chat_models, UPSTREAM_FUNCTION, None)
    assert original is not None and callable(original), (
        f"langchain_anthropic.chat_models.{UPSTREAM_FUNCTION} has moved. The reasoning-"
        "token shim no longer applies; find the new seam or drop the shim."
    )


def test_upstream_still_drops_the_reasoning_count(upstream):
    """Anthropic reports thinking_tokens; upstream's UsageMetadata omits it.

    When this fails, upstream has fixed the bug — delete `_anthropic_usage.py`, its
    call site in `factory.py`, and this module.
    """
    original = _pristine(getattr(upstream, UPSTREAM_FUNCTION))

    reported = _usage(thinking=37)
    details = reported.output_tokens_details
    assert details is not None and details.thinking_tokens == 37

    assert "output_token_details" not in original(reported), (
        "langchain-anthropic now populates output_token_details itself. "
        "The shim is obsolete — remove it."
    )


# ── The shim's behaviour ─────────────────────────────────────────────────────


def test_shim_surfaces_reasoning_tokens_on_a_complete_response(upstream):
    install()
    usage = getattr(upstream, UPSTREAM_FUNCTION)(_usage(thinking=37))

    assert usage["output_token_details"]["reasoning"] == 37


def test_shim_surfaces_reasoning_tokens_on_the_streaming_path(upstream):
    """The streaming path is the one a chat surface actually runs."""
    install()
    usage = getattr(upstream, UPSTREAM_FUNCTION)(_delta_usage(thinking=37))

    assert usage["output_token_details"]["reasoning"] == 37


def test_a_reported_zero_is_preserved(upstream):
    """Zero reasoning tokens is a report, not an absence — keep them distinguishable."""
    install()
    usage = getattr(upstream, UPSTREAM_FUNCTION)(_usage(thinking=0))

    assert usage["output_token_details"]["reasoning"] == 0


def test_no_breakdown_reported_adds_no_key(upstream):
    """A non-reasoning turn must look exactly as it did before the shim."""
    install()
    patched = getattr(upstream, UPSTREAM_FUNCTION)
    plain = _usage(thinking=None)

    assert "output_token_details" not in patched(plain)
    assert patched(plain) == _pristine(patched)(plain)


def test_shim_does_not_disturb_upstream_input_token_math(upstream):
    """Everything the shim does not own must pass through byte-identical.

    Anthropic excludes cached tokens from `input_tokens` and upstream adds them back.
    That arithmetic stays upstream's — the shim delegates and only appends.
    """
    original = _pristine(getattr(upstream, UPSTREAM_FUNCTION))
    cached = _usage(
        thinking=37, cache_read_input_tokens=400, cache_creation_input_tokens=800
    )
    before = original(cached)

    install()
    after = getattr(upstream, UPSTREAM_FUNCTION)(cached)

    assert after["input_tokens"] == before["input_tokens"]
    assert after["input_token_details"] == before["input_token_details"]
    assert after["total_tokens"] == before["total_tokens"]
    assert after["output_tokens"] == before["output_tokens"]


def test_install_is_idempotent(upstream):
    """Repeated installs leave exactly one wrapper, not a stack of them."""
    install()
    once = getattr(upstream, UPSTREAM_FUNCTION)

    install()
    install()
    twice = getattr(upstream, UPSTREAM_FUNCTION)

    assert twice is once
    assert twice(_usage(thinking=37))["output_token_details"]["reasoning"] == 37


def test_shim_defers_to_upstream_if_it_ever_populates_the_key(upstream):
    """If upstream starts reporting reasoning, its value wins — we never overwrite."""

    def upstream_with_reasoning(anthropic_usage):
        return {
            "input_tokens": 1,
            "output_tokens": 2,
            "total_tokens": 3,
            "output_token_details": {"reasoning": 999},
        }

    setattr(upstream, UPSTREAM_FUNCTION, upstream_with_reasoning)
    install()

    usage = getattr(upstream, UPSTREAM_FUNCTION)(_usage(thinking=37))

    assert usage["output_token_details"]["reasoning"] == 999


# ── The reader ───────────────────────────────────────────────────────────────


def test_reasoning_tokens_from_reads_both_usage_shapes():
    assert reasoning_tokens_from(_usage(thinking=37)) == 37
    assert reasoning_tokens_from(_delta_usage(thinking=37)) == 37
    assert reasoning_tokens_from(_usage(thinking=0)) == 0
    assert reasoning_tokens_from(_usage(thinking=None)) is None
    assert reasoning_tokens_from(object()) is None


# ── End to end ───────────────────────────────────────────────────────────────


def test_extract_usage_reports_anthropic_reasoning_tokens_end_to_end(upstream):
    """The whole point: the count Anthropic reported reaches NormalizedUsage.

    Builds the usage_metadata through the real integration rather than by hand, so
    this cannot go vacuously green the way the original contract fixture did.
    """
    install()
    metadata = getattr(upstream, UPSTREAM_FUNCTION)(
        _usage(thinking=37, cache_read_input_tokens=400)
    )

    usage = extract_usage(AIMessage(content="x", usage_metadata=metadata))

    assert usage.reasoning_output_tokens == 37
    assert usage.cache_read_input_tokens == 400


def test_get_chat_model_installs_the_shim(upstream):
    """Constructing an Anthropic model is what arms the shim in production."""
    setattr(upstream, UPSTREAM_FUNCTION, _pristine(getattr(upstream, UPSTREAM_FUNCTION)))
    from agentforge_runtime.llm.factory import get_chat_model

    get_chat_model("anthropic", "claude-sonnet-4-6", api_key="test-key-not-used")

    usage = getattr(upstream, UPSTREAM_FUNCTION)(_usage(thinking=37))
    assert usage["output_token_details"]["reasoning"] == 37
