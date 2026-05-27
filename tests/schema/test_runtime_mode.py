"""Tests for ProjectConfig.runtime_mode + runtime_overrides (Branch B1.4)."""
from __future__ import annotations

import warnings

import pytest

from agentforge.schema.models import MIGRATABLE_RUNTIME_MODULES, ProjectConfig


def _minimal() -> dict:
    return {
        "metadata": {
            "name": "test",
            "description": "x",
            "python_version": "3.11",
            "author": "a",
            "email": "a@b.c",
        },
        "agents": [
            {
                "key": "search",
                "class_name": "SearchAgent",
                "llm_provider": "openai",
                "llm_model": "gpt-4o-mini",
                "system_prompt": "x",
                "tools": [],
                "needs_validation": False,
            }
        ],
        "database": {"backend": "postgres", "tables": []},
        "workflow": {"default_intent": "search"},
    }


def test_default_runtime_mode_is_linked() -> None:
    config = ProjectConfig.model_validate(_minimal())
    assert config.runtime_mode == "linked"
    assert config.runtime_overrides == {}


def test_runtime_mode_vendored() -> None:
    data = _minimal() | {"runtime_mode": "vendored"}
    config = ProjectConfig.model_validate(data)
    assert config.runtime_mode == "vendored"


def test_runtime_overrides_known_key() -> None:
    data = _minimal() | {"runtime_overrides": {"base_agent": "vendored"}}
    config = ProjectConfig.model_validate(data)
    assert config.runtime_overrides == {"base_agent": "vendored"}


def test_runtime_overrides_unknown_key_raises() -> None:
    data = _minimal() | {"runtime_overrides": {"nonexistent_module": "vendored"}}
    with pytest.raises(ValueError, match="Unknown runtime_overrides keys"):
        ProjectConfig.model_validate(data)


def test_migratable_modules_constant_includes_base_agent_and_registry() -> None:
    assert "base_agent" in MIGRATABLE_RUNTIME_MODULES
    assert "registry" in MIGRATABLE_RUNTIME_MODULES


def test_legacy_yaml_without_runtime_mode_still_validates() -> None:
    # Existing scaffolded projects' YAML files lack runtime_mode entirely;
    # they must continue to parse without error using the default.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        config = ProjectConfig.model_validate(_minimal())
    assert config.runtime_mode == "linked"
