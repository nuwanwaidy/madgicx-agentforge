"""Tests for the validation_node.py.j2 capability-gating branch (TODO-A2.6).

The template contains a ``{% if router_capabilities.supports_structured_output %}``
branch:

- **True**  (e.g. openai): emits ``with_structured_output(ValidationResult)`` —
  native structured output via the provider SDK.
- **False** (e.g. ollama): emits a prompt-template fallback that asks the model
  for raw JSON and parses it with ``json.loads`` / pydantic ``ValidationError``.

Every other snapshot test uses openai (the default), so the fallback branch was
not covered. These two tests close that gap.
"""
from __future__ import annotations

import ast

from agentforge.engine.renderer import TemplateRenderer
from agentforge.schema.models import ProjectConfig

# ── Constants ─────────────────────────────────────────────────────────────────

_VALIDATION_NODE_KEY = "backend/graph/nodes/validation_node.py"

# Fallback-branch markers (from validation_node.py.j2 fallback block)
_FALLBACK_MARKERS = (
    "json.loads(",
    "ValidationError",
    "Respond ONLY with valid JSON",
)

# Native-output marker
_NATIVE_MARKER = "with_structured_output("


# ── Helpers ───────────────────────────────────────────────────────────────────


def _make_config(
    router_llm_provider: str,
    router_llm_model: str,
) -> ProjectConfig:
    """Build the smallest ProjectConfig that triggers validation_node emission."""
    return ProjectConfig.model_validate(
        {
            "metadata": {
                "name": "capability_test_project",
                "description": "Capability gating test",
                "python_version": "3.11",
                "author": "Test Author",
                "email": "test@example.com",
            },
            "agents": [
                {
                    "key": "search",
                    "class_name": "SearchAgent",
                    "llm_model": "gpt-4o-mini",
                    "system_prompt": "You are a helpful assistant.",
                    "tools": [
                        {
                            "name": "web_search",
                            "description": "Search the web for information",
                        }
                    ],
                    "needs_validation": True,
                }
            ],
            "database": {"backend": "postgres", "tables": []},
            "workflow": {
                "default_intent": "search",
                "enable_feedback_loop": False,
                "enable_validation_node": True,
                "router_llm_provider": router_llm_provider,
                "router_llm_model": router_llm_model,
            },
        }
    )


def _render_dict(config: ProjectConfig) -> dict[str, str]:
    """Return render_all output keyed by str(path)."""
    return {str(path): content for path, content in TemplateRenderer().render_all(config)}


# ── Tests ─────────────────────────────────────────────────────────────────────


def test_validation_node_uses_structured_output_when_supported() -> None:
    """When router_llm_provider='openai', the native structured-output path is rendered.

    openai has supports_structured_output=True in providers_meta.PROVIDERS, so
    the Jinja branch emits ``llm.with_structured_output(ValidationResult)``.
    The fallback json.loads path must be absent.
    """
    config = _make_config(router_llm_provider="openai", router_llm_model="gpt-4o-mini")
    files = _render_dict(config)

    assert _VALIDATION_NODE_KEY in files, (
        f"Expected '{_VALIDATION_NODE_KEY}' in rendered output but it was absent. "
        "Check that enable_validation_node=True triggers emission."
    )
    source = files[_VALIDATION_NODE_KEY]

    assert _NATIVE_MARKER in source, (
        f"Expected '{_NATIVE_MARKER}' in validation_node for openai provider "
        "(supports_structured_output=True) but it is absent."
    )
    for marker in _FALLBACK_MARKERS:
        assert marker not in source, (
            f"Fallback marker {marker!r} must not appear in the native-output path "
            "(router_llm_provider='openai')."
        )

    ast.parse(source)


def test_validation_node_uses_fallback_when_unsupported() -> None:
    """When router_llm_provider='ollama', the JSON-parse fallback path is rendered.

    ollama has supports_structured_output=False in providers_meta.PROVIDERS, so
    the Jinja branch emits the json.loads fallback with a prompt-append strategy.
    The native with_structured_output call must be absent.

    The rendered fallback also includes a comment that guides the user to switch
    to a provider with supports_structured_output=True when they hit parse errors.
    """
    config = _make_config(router_llm_provider="ollama", router_llm_model="llama3")
    files = _render_dict(config)

    assert _VALIDATION_NODE_KEY in files, (
        f"Expected '{_VALIDATION_NODE_KEY}' in rendered output but it was absent. "
        "Check that enable_validation_node=True triggers emission."
    )
    source = files[_VALIDATION_NODE_KEY]

    for marker in _FALLBACK_MARKERS:
        assert marker in source, (
            f"Expected fallback marker {marker!r} in validation_node for ollama provider "
            "(supports_structured_output=False) but it is absent."
        )

    assert _NATIVE_MARKER not in source, (
        f"'{_NATIVE_MARKER}' must not appear in the fallback path "
        "(router_llm_provider='ollama')."
    )

    # The fallback block includes a structured-output limitation comment that
    # guides users to switch providers when parse errors occur.
    assert "supports_structured_output=True" in source, (
        "Expected a comment referencing 'supports_structured_output=True' in the "
        "fallback branch to guide users toward a capable provider, but it is absent."
    )

    ast.parse(source)
