"""Render tests for llm_factory.py.j2 (TODO-A2.4).

Verifies that:
- ``backend/llm/__init__.py`` and ``backend/llm/factory.py`` are emitted for
  every project config (unconditional emission wired in TODO-A2.5).
- The rendered factory file is syntactically valid Python.
- The rendered factory contains the expected public symbols.
- Lazy imports are NOT at module top-level.
- The rendered factory is importable and ``registered_providers()`` returns
  all four built-in providers.
"""
from __future__ import annotations

import ast
import importlib.util
import sys
from pathlib import Path

import pytest

from agentforge.engine.renderer import TemplateRenderer
from agentforge.schema.models import ProjectConfig


# ── Constants ─────────────────────────────────────────────────────────────────

_FACTORY_PATH = "backend/llm/factory.py"
_INIT_PATH = "backend/llm/__init__.py"

_EXPECTED_SYMBOLS = [
    "class ChatModelFactory(Protocol)",
    "class EnvVar",
    "class Capabilities",
    "_REGISTRY: dict",
    "def register_provider(",
    "def get_chat_model(",
    "def get_capabilities(",
    "def get_provider_env_vars(",
    '@register_provider("openai")',
    '@register_provider("anthropic")',
    '@register_provider("google")',
    '@register_provider("ollama")',
]

_LAZY_IMPORT_LINES = [
    "from langchain_openai import",
    "from langchain_anthropic import",
    "from langchain_google_genai import",
    "from langchain_ollama import",
]

_BUILTIN_PROVIDERS = ["anthropic", "google", "ollama", "openai"]


# ── Helpers ───────────────────────────────────────────────────────────────────


def _make_config() -> ProjectConfig:
    """Build a minimal valid ProjectConfig sufficient to trigger rendering.

    Pinned to runtime_overrides={"factory": "vendored"} so this file inspects
    the vendored factory body. The linked stub re-exports from the runtime;
    runtime-side assertions belong in agentforge-runtime/tests/test_factory.py.
    """
    return ProjectConfig.model_validate(
        {
            "metadata": {
                "name": "factory_render_test",
                "description": "LLM factory render test project",
                "python_version": "3.11",
                "author": "Test Author",
                "email": "test@example.com",
            },
            "runtime_overrides": {"factory": "vendored"},
            "agents": [
                {
                    "key": "search",
                    "class_name": "SearchAgent",
                    "llm_model": "gpt-4o-mini",
                    "system_prompt": "You are a helpful assistant.",
                    "tools": [],
                    "needs_validation": False,
                }
            ],
            "database": {"backend": "postgres", "tables": []},
            "workflow": {
                "default_intent": "search",
                "enable_feedback_loop": False,
                "enable_validation_node": False,
            },
        }
    )


def _render_dict(config: ProjectConfig) -> dict[str, str]:
    """Return render_all output as a dict keyed by str(path)."""
    return {str(path): content for path, content in TemplateRenderer().render_all(config)}


# ── Tests ─────────────────────────────────────────────────────────────────────


def test_factory_emitted_unconditionally() -> None:
    """Both backend/llm/__init__.py and backend/llm/factory.py are always rendered."""
    files = _render_dict(_make_config())

    assert _INIT_PATH in files, (
        f"Expected {_INIT_PATH!r} in rendered output but it is absent. "
        "Check STATIC_TEMPLATE_MAP for the unconditional __init__.py.j2 entry."
    )
    assert _FACTORY_PATH in files, (
        f"Expected {_FACTORY_PATH!r} in rendered output but it is absent. "
        "Check STATIC_TEMPLATE_MAP for the unconditional llm_factory.py.j2 entry."
    )


def test_factory_renders_valid_python() -> None:
    """Rendered backend/llm/factory.py must be syntactically valid Python."""
    files = _render_dict(_make_config())
    source = files[_FACTORY_PATH]

    # ast.parse raises SyntaxError on invalid Python — that will fail the test.
    ast.parse(source)


def test_factory_contains_expected_symbols() -> None:
    """Rendered factory must contain all public symbols and provider decorators."""
    files = _render_dict(_make_config())
    source = files[_FACTORY_PATH]

    for symbol in _EXPECTED_SYMBOLS:
        assert symbol in source, (
            f"Expected symbol {symbol!r} not found in rendered {_FACTORY_PATH!r}."
        )


def test_factory_uses_lazy_imports() -> None:
    """Provider-specific imports must NOT appear in the first 30 lines of the file.

    Each provider's langchain import lives inside a ``create()`` method body,
    not at module top-level. This prevents import-time failures when a
    project only installs one provider's SDK.
    """
    files = _render_dict(_make_config())
    source = files[_FACTORY_PATH]

    header_lines = "\n".join(source.splitlines()[:30])

    for import_line in _LAZY_IMPORT_LINES:
        assert import_line not in header_lines, (
            f"Lazy import {import_line!r} appears in the first 30 lines of "
            f"{_FACTORY_PATH!r} — it must live inside a create() method body only."
        )


def test_factory_importable_when_copied_to_backend(tmp_path: Path) -> None:
    """Rendered factory is importable and registers all four built-in providers."""
    files = _render_dict(_make_config())
    source = files[_FACTORY_PATH]

    # Write to a temp file so importlib can load it in isolation.
    factory_file = tmp_path / "factory.py"
    factory_file.write_text(source, encoding="utf-8")

    module_name = "test_factory_isolated"
    # Remove any previous load of this module name to keep tests hermetic.
    sys.modules.pop(module_name, None)

    spec = importlib.util.spec_from_file_location(module_name, factory_file)
    assert spec is not None and spec.loader is not None, (
        "importlib could not build a module spec from the rendered factory file."
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)  # type: ignore[union-attr]

    providers = module.registered_providers()
    assert providers == _BUILTIN_PROVIDERS, (
        f"Expected registered_providers() == {_BUILTIN_PROVIDERS!r} "
        f"but got {providers!r}."
    )
