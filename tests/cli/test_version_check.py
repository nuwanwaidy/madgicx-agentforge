"""Tests for the CLI ↔ runtime version-compatibility check."""
from __future__ import annotations

import io
import sys
import types

import pytest

from agentforge.cli import version_check as vc


@pytest.fixture
def stderr_buf() -> io.StringIO:
    return io.StringIO()


def _fake_runtime(version: str) -> types.ModuleType:
    mod = types.ModuleType("agentforge_runtime")
    mod.__version__ = version  # type: ignore[attr-defined]
    return mod


def test_silent_when_runtime_not_installed(monkeypatch, stderr_buf) -> None:
    monkeypatch.setitem(sys.modules, "agentforge_runtime", None)
    monkeypatch.delitem(sys.modules, "agentforge_runtime", raising=False)
    # Force ImportError by hiding any installed copy.
    import builtins as _b
    orig_import = _b.__import__

    def _block(name, *args, **kwargs):
        if name == "agentforge_runtime":
            raise ImportError("blocked for test")
        return orig_import(name, *args, **kwargs)

    monkeypatch.setattr(_b, "__import__", _block)
    vc.check_runtime_compatibility(stream=stderr_buf)
    assert stderr_buf.getvalue() == ""


def test_silent_on_compatible_runtime(monkeypatch, stderr_buf) -> None:
    floor = vc.__compatible_runtime__
    compatible = f"{floor[0]}.{floor[1]}.5"
    monkeypatch.setitem(sys.modules, "agentforge_runtime", _fake_runtime(compatible))
    vc.check_runtime_compatibility(stream=stderr_buf)
    assert stderr_buf.getvalue() == ""


def test_warns_on_older_minor(monkeypatch, stderr_buf) -> None:
    floor = vc.__compatible_runtime__
    if floor[1] == 0:
        pytest.skip("CLI floor is 0; cannot test 'older minor' branch")
    older = f"{floor[0]}.{floor[1] - 1}.0"
    monkeypatch.setitem(sys.modules, "agentforge_runtime", _fake_runtime(older))
    vc.check_runtime_compatibility(stream=stderr_buf)
    assert "older than this" in stderr_buf.getvalue()


def test_warns_on_major_mismatch(monkeypatch, stderr_buf) -> None:
    floor = vc.__compatible_runtime__
    different_major = f"{floor[0] + 1}.0.0"
    monkeypatch.setitem(sys.modules, "agentforge_runtime", _fake_runtime(different_major))
    vc.check_runtime_compatibility(stream=stderr_buf)
    assert "major" in stderr_buf.getvalue().lower()
