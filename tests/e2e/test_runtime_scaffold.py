"""E2E: scaffold a project, install it with agentforge-runtime, verify imports resolve.

Gated behind RUN_E2E=1 because it pip-installs from the local sibling package
and exercises the full scaffolded import graph (langchain-core, structlog, etc.).
Do not run in CI without intent.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from .conftest import render_yaml_to_dict


pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_E2E") != "1",
    reason="set RUN_E2E=1 to run; this test installs packages into the current venv",
)


_REPO_ROOT = Path(__file__).resolve().parents[2]


def _scaffold_full_project_to(target: Path) -> None:
    """Render examples/project.full.yaml into target via render_yaml_to_dict + write."""
    files = render_yaml_to_dict(_REPO_ROOT / "examples" / "project.full.yaml")
    for rel, content in files.items():
        out_path = target / rel
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content)


def test_scaffold_imports_resolve_with_runtime_installed(tmp_path: Path) -> None:
    """Scaffold full project, ensure backend imports resolve via agentforge_runtime."""
    project_dir = tmp_path / "scaffold"
    project_dir.mkdir()
    _scaffold_full_project_to(project_dir)

    # Sanity: the runtime is installed in this venv (the test runs in the repo
    # venv where agentforge-runtime is pip-installed editable in dev setup).
    import agentforge_runtime  # noqa: F401

    # Probe-import the most-import-heavy stubs by running a child Python with
    # the scaffold's backend/ on sys.path.
    backend_dir = project_dir / "backend"
    script = (
        f"import sys; sys.path.insert(0, {str(backend_dir)!r}); "
        "import agents.base_agent; import agents.registry; "
        "import llm.factory; import graph.state; "
        "import security.sanitizer; "
        "print('ok')"
    )
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    assert result.returncode == 0, (
        f"Scaffolded imports failed.\nstdout: {result.stdout}\nstderr: {result.stderr}"
    )
    assert result.stdout.strip() == "ok"


def test_version_marker_present_in_scaffold(tmp_path: Path) -> None:
    """`.agentforge-version` records CLI + runtime floor in a stable format."""
    project_dir = tmp_path / "scaffold"
    project_dir.mkdir()
    _scaffold_full_project_to(project_dir)

    marker = project_dir / ".agentforge-version"
    assert marker.exists()
    content = marker.read_text()
    assert "cli_version=" in content
    assert "runtime_floor=" in content
