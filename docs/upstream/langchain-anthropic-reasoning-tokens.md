# Upstream report — `langchain-anthropic` discards Anthropic's reasoning-token count

**Status:** ready to file against [`langchain-ai/langchain`](https://github.com/langchain-ai/langchain) (package: `libs/partners/anthropic`).
**Found:** 2026-07-21, while wiring reasoning-token telemetry for ADR-0015 (TODO-6).
**Our compensation:** `agentforge-runtime/agentforge_runtime/llm/_anthropic_usage.py`.

---

## Summary

`ChatAnthropic` never populates `usage_metadata["output_token_details"]`, so the
reasoning-token count Anthropic reports is discarded. `UsageMetadata.output_token_details`
has a `reasoning` key defined for exactly this purpose and `ChatOpenAI` fills it, so the
two integrations disagree on a field consumers are told is provider-neutral.

## Affected versions

Both ends of the range are affected, so this is not a regression and no version bump
avoids it:

| Package | Versions verified |
|---|---|
| `langchain-anthropic` | **0.3.22** (last 0.3.x) and **1.4.8** (latest at time of writing) |
| `langchain-core` | 0.3.86 |
| `anthropic` | 0.105.2 and 0.117.0 |

## What the provider reports

The Anthropic SDK exposes the count on both response shapes:

- `anthropic.types.Usage.output_tokens_details.thinking_tokens` — complete response
- `anthropic.types.message_delta_usage.MessageDeltaUsage.output_tokens_details.thinking_tokens` — streaming

Per the SDK's own docstring:

> Number of output tokens the model generated as internal reasoning, including the
> thinking-block delimiter tokens. […] Always ≤ `output_tokens`;
> `output_tokens - thinking_tokens` approximates the non-reasoning output.

## Reproduction

No API key or network required — `_create_usage_metadata` is a pure function of the
usage object.

```python
from anthropic.types import Usage
from anthropic.types.message_delta_usage import MessageDeltaUsage
from anthropic.types.output_tokens_details import OutputTokensDetails
from langchain_anthropic.chat_models import _create_usage_metadata

reported = Usage(
    input_tokens=100,
    output_tokens=50,
    output_tokens_details=OutputTokensDetails(thinking_tokens=37),
)
print(reported.output_tokens_details.thinking_tokens)   # 37
print(_create_usage_metadata(reported))

streaming = MessageDeltaUsage(
    output_tokens=50,
    output_tokens_details=OutputTokensDetails(thinking_tokens=37),
)
print(_create_usage_metadata(streaming))
```

**Actual** — `output_token_details` is absent from both:

```
37
{'input_tokens': 100, 'output_tokens': 50, 'total_tokens': 150, 'input_token_details': {}}
{'input_tokens': 0, 'output_tokens': 50, 'total_tokens': 50, 'input_token_details': {}}
```

**Expected** — `{'reasoning': 37}` under `output_token_details`, matching what
`ChatOpenAI` produces for a reasoning model.

## Root cause

`_create_usage_metadata` (`langchain_anthropic/chat_models.py`) builds only
`input_token_details`. It is the single function behind both the non-streaming and
streaming call sites, so the value is dropped on every path:

```python
    return UsageMetadata(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=input_tokens + output_tokens,
        input_token_details=InputTokenDetails(
            **{k: v for k, v in input_token_details.items() if v is not None},
        ),
        # no output_token_details
    )
```

## Why it fails silently

`langchain_core.messages.ai.OutputTokenDetails` is a `total=False` TypedDict
("Does *not* need to have all keys"), and `output_token_details` is itself optional on
`UsageMetadata`. Omitting it is schema-legal, so nothing raises and defensive readers
return `0`. **A turn that reasoned heavily is indistinguishable from one that did not
reason at all** — the failure mode is silently wrong telemetry, not an error.

The value is also unrecoverable downstream: on the streaming path the emitted
`AIMessageChunk.response_metadata` carries only `stop_reason`, `stop_sequence` and
(optionally) `context_management`. Nothing retains `output_tokens_details`, so a
consumer cannot repair this after the fact — hence the need to intercept the function
itself.

Note the two spellings, which make this easy to miss on review: the Anthropic SDK says
`output_tokens_details.thinking_tokens` (plural "tokens"), LangChain says
`output_token_details.reasoning` (singular, renamed key).

## Proposed fix

`chat_models.py` currently imports only `InputTokenDetails` (line 38), so the sibling
type needs importing too:

```diff
-from langchain_core.messages.ai import InputTokenDetails, UsageMetadata
+from langchain_core.messages.ai import (
+    InputTokenDetails,
+    OutputTokenDetails,
+    UsageMetadata,
+)
```

```diff
+    # Omit output_token_details entirely when the provider reported no breakdown, so
+    # non-reasoning responses keep exactly their current shape.
+    output_details: dict = {}
+    details = getattr(anthropic_usage, "output_tokens_details", None)
+    if details is not None and getattr(details, "thinking_tokens", None) is not None:
+        output_details["output_token_details"] = OutputTokenDetails(
+            reasoning=details.thinking_tokens
+        )
+
     return UsageMetadata(
         input_tokens=input_tokens,
         output_tokens=output_tokens,
         total_tokens=input_tokens + output_tokens,
         input_token_details=InputTokenDetails(
             **{k: v for k, v in input_token_details.items() if v is not None},
         ),
+        **output_details,
     )
```

Verified against 0.3.22 by applying the patch to the installed package:

```
reasoning=37   -> {..., 'output_token_details': {'reasoning': 37}}
streaming      -> {..., 'output_token_details': {'reasoning': 37}}
reported 0     -> {..., 'output_token_details': {'reasoning': 0}}
no breakdown   -> {'input_tokens': 1, 'output_tokens': 1, 'total_tokens': 2, 'input_token_details': {}}
```

Two details this preserves deliberately: a reported `0` stays distinct from "no
breakdown reported" (only the former means the model did no thinking), and the key is
absent rather than empty when the provider sends no `output_tokens_details`, so
non-reasoning responses are byte-identical to today.

We are happy to open the PR if maintainers would like it.

## Our interim compensation

`_anthropic_usage.py` wraps `_create_usage_metadata` at the module level (both call
sites resolve it as a global at call time, so one wrapper covers both), delegating all
existing arithmetic and only appending `output_token_details.reasoning`. It defers to
any `reasoning` value upstream supplies, so a fixed upstream is never overwritten.

`tests/test_anthropic_usage_shim.py` fails loudly if the private symbol is renamed, and
`test_upstream_still_drops_the_reasoning_count` fails once upstream populates the key —
that failure is the signal to delete the shim, its call site, and the test module.
