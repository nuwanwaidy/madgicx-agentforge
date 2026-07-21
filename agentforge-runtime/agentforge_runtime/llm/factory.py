"""Provider-agnostic LLM factory for scaffolded AgentForge projects.

This module is the single entry point all scaffolded agent code uses to
acquire a LangChain `BaseChatModel`. Providers register themselves at
import time via `@register_provider`. Project owners can register custom
providers by defining a class in `backend/llm/custom_providers.py` and
importing it from `main.py` at startup.

Built-in providers: openai, anthropic, google, ollama.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Protocol, runtime_checkable

# Type-checking-only import to avoid hard dependency on langchain_core at
# module import time (lazy imports per provider below).
if TYPE_CHECKING:
    from langchain_core.language_models import BaseChatModel


# ── Data structures ──────────────────────────────────────────────────────────


@dataclass(frozen=True)
class EnvVar:
    """A single environment variable a provider needs at runtime.

    Project scaffolding code reads these via `get_provider_env_vars(provider)`
    to emit only the env vars a project actually uses.
    """

    name: str
    required: bool = True
    secret: bool = True


@dataclass(frozen=True)
class Capabilities:
    """Capability flags declared by each provider.

    Templates that need a specific capability (structured output, tool calling,
    etc.) gate their emission on these flags at scaffold time. Capabilities
    are declared at the *provider* level for simplicity; per-model overrides
    are an extension point projects can implement.
    """

    supports_tools: bool = False
    supports_structured_output: bool = False
    supports_streaming: bool = False
    supports_vision: bool = False
    supports_json_mode: bool = False
    # Provider can emit reasoning / extended-thinking tokens. Request it by passing
    # the provider's native kwarg to get_chat_model — Anthropic
    # thinking={"type": "enabled", "budget_tokens": N}; OpenAI reasoning={"effort": ...}
    # or use_responses_api=True. Counts surface via NormalizedUsage.reasoning_output_tokens.
    supports_reasoning: bool = False
    # Provider supports CALLER-CONTROLLED prompt-cache markers (Anthropic cache_control
    # content blocks). OpenAI caches implicitly with no caller control, so its flag stays
    # False even though it caches. Counts surface via NormalizedUsage.cache_*_input_tokens.
    supports_prompt_caching: bool = False


@runtime_checkable
class ChatModelFactory(Protocol):
    """Protocol every registered provider implements."""

    capabilities: Capabilities
    env_vars: list[EnvVar]

    def create(self, model: str, **kwargs: Any) -> "BaseChatModel":  # noqa: D401
        """Return a BaseChatModel for the given model identifier."""
        ...


# ── Registry ─────────────────────────────────────────────────────────────────


_REGISTRY: dict[str, ChatModelFactory] = {}


def register_provider(name: str) -> Callable[[type], type]:
    """Decorator that registers a provider class under `name`.

    The class is instantiated immediately and stored in the registry —
    instances are reused across all `get_chat_model` calls.
    """

    def decorator(cls: type) -> type:
        if name in _REGISTRY:
            warnings.warn(
                f"Provider {name!r} is already registered; replacing.",
                UserWarning,
                stacklevel=2,
            )
        _REGISTRY[name] = cls()
        return cls

    return decorator


def get_chat_model(provider: str, model: str, **kwargs: Any) -> "BaseChatModel":
    """Return a BaseChatModel for (provider, model).

    Raises ValueError with a descriptive message if `provider` is not in
    the registry. Project owners should register custom providers before
    calling this — typically via an import in `main.py`.
    """
    if provider not in _REGISTRY:
        raise ValueError(
            f"Unknown LLM provider {provider!r}. "
            f"Registered providers: {sorted(_REGISTRY)}. "
            "To add a custom provider, define a class decorated with "
            "@register_provider in backend/llm/custom_providers.py and "
            "import it from main.py."
        )
    return _REGISTRY[provider].create(model, **kwargs)


def get_capabilities(provider: str) -> Capabilities:
    """Return the Capabilities for a registered provider."""
    if provider not in _REGISTRY:
        raise ValueError(
            f"Unknown LLM provider {provider!r}. "
            f"Registered providers: {sorted(_REGISTRY)}."
        )
    return _REGISTRY[provider].capabilities


def get_provider_env_vars(provider: str) -> list[EnvVar]:
    """Return the EnvVar list for a registered provider."""
    if provider not in _REGISTRY:
        raise ValueError(
            f"Unknown LLM provider {provider!r}. "
            f"Registered providers: {sorted(_REGISTRY)}."
        )
    return _REGISTRY[provider].env_vars


def registered_providers() -> list[str]:
    """Return the sorted list of registered provider names."""
    return sorted(_REGISTRY)


# ── Built-in providers ───────────────────────────────────────────────────────


@register_provider("openai")
class _OpenAIFactory:
    capabilities = Capabilities(
        supports_tools=True,
        supports_structured_output=True,
        supports_streaming=True,
        supports_vision=True,
        supports_json_mode=True,
        supports_reasoning=True,  # o-series / reasoning models via reasoning= or use_responses_api
        supports_prompt_caching=False,  # OpenAI caches implicitly; no caller-controlled markers
    )
    env_vars = [EnvVar("OPENAI_API_KEY", required=True, secret=True)]

    def create(self, model: str, **kwargs: Any) -> "BaseChatModel":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=model, **kwargs)


@register_provider("anthropic")
class _AnthropicFactory:
    capabilities = Capabilities(
        supports_tools=True,
        supports_structured_output=True,
        supports_streaming=True,
        supports_vision=True,
        supports_json_mode=False,  # Anthropic uses XML-style tool use, not JSON mode
        supports_reasoning=True,  # extended thinking via thinking={"type": "enabled", ...}
        supports_prompt_caching=True,  # caller-controlled cache_control content blocks
    )
    env_vars = [EnvVar("ANTHROPIC_API_KEY", required=True, secret=True)]

    def create(self, model: str, **kwargs: Any) -> "BaseChatModel":
        from langchain_anthropic import ChatAnthropic

        from ._anthropic_usage import install as _install_reasoning_usage_shim

        # langchain-anthropic discards Anthropic's reasoning-token count on every
        # released version; without this, supports_reasoning=True above is a promise
        # NormalizedUsage cannot keep. See _anthropic_usage.py.
        _install_reasoning_usage_shim()

        return ChatAnthropic(model=model, **kwargs)


@register_provider("google")
class _GoogleFactory:
    capabilities = Capabilities(
        supports_tools=True,
        supports_structured_output=True,
        supports_streaming=True,
        supports_vision=True,
        supports_json_mode=True,
        supports_reasoning=True,  # Gemini thinking models expose a thinking budget
        supports_prompt_caching=False,  # implicit / context-cache API, not caller cache_control markers
    )
    env_vars = [EnvVar("GOOGLE_API_KEY", required=True, secret=True)]

    def create(self, model: str, **kwargs: Any) -> "BaseChatModel":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(model=model, **kwargs)


@register_provider("ollama")
class _OllamaFactory:
    # Conservative — Ollama models vary widely in tool/structured-output support.
    # Projects can re-register with their own capability flags if needed.
    capabilities = Capabilities(
        supports_tools=False,
        supports_structured_output=False,
        supports_streaming=True,
        supports_vision=False,
        supports_json_mode=False,
        supports_reasoning=False,
        supports_prompt_caching=False,
    )
    env_vars = [EnvVar("OLLAMA_BASE_URL", required=False, secret=False)]

    def create(self, model: str, **kwargs: Any) -> "BaseChatModel":
        from langchain_ollama import ChatOllama

        return ChatOllama(model=model, **kwargs)
