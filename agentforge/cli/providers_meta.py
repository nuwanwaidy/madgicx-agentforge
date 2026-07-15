"""CLI-side mirror of agentforge/templates/llm_factory.py.j2 provider metadata.

This data is read at SCAFFOLD TIME by the engine (for capability gating in
templates and conditional dependency emission). The single source of truth
for RUNTIME is the rendered llm/factory.py module in each scaffolded project.

This module mirrors the data in the template; tests/test_provider_metadata_sync.py
asserts the two stay in sync.

When adding a new provider:
  1. Add the @register_provider entry to llm_factory.py.j2.
  2. Add a matching entry here.
  3. The contract test will pass.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EnvVar:
    name: str
    required: bool = True
    secret: bool = True


@dataclass(frozen=True)
class Capabilities:
    supports_tools: bool = False
    supports_structured_output: bool = False
    supports_streaming: bool = False
    supports_vision: bool = False
    supports_json_mode: bool = False
    # Provider can emit reasoning / extended-thinking tokens (see runtime factory.py).
    supports_reasoning: bool = False
    # Provider supports caller-controlled prompt-cache markers (see runtime factory.py).
    supports_prompt_caching: bool = False


@dataclass(frozen=True)
class ProviderMeta:
    name: str
    capabilities: Capabilities
    env_vars: tuple[EnvVar, ...]  # tuple, not list, so the dataclass stays hashable
    # PEP 508 requirement strings (e.g. "langchain-openai>=0.1.0"). Consumed by
    # the scaffold-time templates for requirements.txt and pyproject.toml.
    pip_packages: tuple[str, ...] = ()


PROVIDERS: dict[str, ProviderMeta] = {
    "openai": ProviderMeta(
        name="openai",
        capabilities=Capabilities(
            supports_tools=True,
            supports_structured_output=True,
            supports_streaming=True,
            supports_vision=True,
            supports_json_mode=True,
            supports_reasoning=True,
            supports_prompt_caching=False,
        ),
        env_vars=(EnvVar("OPENAI_API_KEY", required=True, secret=True),),
        pip_packages=("langchain-openai>=0.1.0", "openai>=1.12.0"),
    ),
    "anthropic": ProviderMeta(
        name="anthropic",
        capabilities=Capabilities(
            supports_tools=True,
            supports_structured_output=True,
            supports_streaming=True,
            supports_vision=True,
            supports_json_mode=False,
            supports_reasoning=True,
            supports_prompt_caching=True,
        ),
        env_vars=(EnvVar("ANTHROPIC_API_KEY", required=True, secret=True),),
        pip_packages=("langchain-anthropic>=0.1.0,<0.4.0",),
    ),
    "google": ProviderMeta(
        name="google",
        capabilities=Capabilities(
            supports_tools=True,
            supports_structured_output=True,
            supports_streaming=True,
            supports_vision=True,
            supports_json_mode=True,
            supports_reasoning=True,
            supports_prompt_caching=False,
        ),
        env_vars=(EnvVar("GOOGLE_API_KEY", required=True, secret=True),),
        pip_packages=("langchain-google-genai>=1.0.0",),
    ),
    "ollama": ProviderMeta(
        name="ollama",
        capabilities=Capabilities(
            supports_tools=False,
            supports_structured_output=False,
            supports_streaming=True,
            supports_vision=False,
            supports_json_mode=False,
            supports_reasoning=False,
            supports_prompt_caching=False,
        ),
        env_vars=(EnvVar("OLLAMA_BASE_URL", required=False, secret=False),),
        pip_packages=("langchain-ollama>=0.1.0",),
    ),
}


def get_provider_meta(provider: str) -> ProviderMeta | None:
    """Return the metadata for a known provider, or None if unknown."""
    return PROVIDERS.get(provider)


def capabilities_for(provider: str) -> Capabilities:
    """Return capabilities for a provider with conservative defaults for unknowns."""
    meta = PROVIDERS.get(provider)
    if meta is None:
        return Capabilities()  # all-False conservative default
    return meta.capabilities
