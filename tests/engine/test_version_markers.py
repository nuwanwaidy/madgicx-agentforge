"""Tests for B3 version marker emission."""
from __future__ import annotations

from agentforge import __compatible_runtime__, __version__ as _cli_version
from agentforge.engine.renderer import TemplateRenderer
from agentforge.schema.models import ProjectConfig


def _make_config() -> ProjectConfig:
    return ProjectConfig.model_validate({
        "metadata": {
            "name": "version_marker_test",
            "description": "B3 version marker test",
            "python_version": "3.11",
            "author": "t",
            "email": "t@example.com",
        },
        "agents": [{
            "key": "search",
            "class_name": "SearchAgent",
            "llm_provider": "openai",
            "llm_model": "gpt-4o-mini",
            "system_prompt": "x",
            "tools": [],
            "needs_validation": False,
        }],
        "database": {"backend": "postgres", "tables": []},
        "workflow": {"default_intent": "search"},
    })


def _render() -> dict[str, str]:
    return {str(p): c for p, c in TemplateRenderer().render_all(_make_config())}


def test_dot_agentforge_version_emitted() -> None:
    files = _render()
    assert ".agentforge-version" in files
    marker = files[".agentforge-version"]
    assert f"cli_version={_cli_version}" in marker
    floor = f"{__compatible_runtime__[0]}.{__compatible_runtime__[1]}"
    assert f"runtime_floor={floor}" in marker


def test_backend_init_records_version() -> None:
    files = _render()
    init = files["backend/__init__.py"]
    assert f'__agentforge_version__ = "{_cli_version}"' in init


def test_requirements_pins_agentforge_runtime() -> None:
    files = _render()
    req = files["requirements.txt"]
    floor = f"{__compatible_runtime__[0]}.{__compatible_runtime__[1]}"
    assert f"agentforge-runtime>={floor}.0" in req
