"""CLI ↔ runtime version compatibility check.

Run at the start of `agentforge new`. If the user has agentforge-runtime
installed, compare its __version__ against the CLI's __compatible_runtime__
floor. Print a stderr warning on mismatch; do not block — the user may be
intentionally pinning an older runtime.
"""
from __future__ import annotations

import sys
from typing import Optional

from .. import __compatible_runtime__


def _parse_major_minor(version: str) -> Optional[tuple[int, int]]:
    """Parse "0.3.1" → (0, 3). Returns None on malformed input."""
    parts = version.split(".")
    if len(parts) < 2:
        return None
    try:
        return int(parts[0]), int(parts[1])
    except ValueError:
        return None


def check_runtime_compatibility(*, stream=sys.stderr) -> None:
    """Inspect the installed agentforge-runtime and warn on incompatibility.

    Silently returns when the runtime is not importable (a brand-new project
    will pip-install it at `make install`-time — absence at scaffold time is
    not a failure mode).
    """
    try:
        import agentforge_runtime  # type: ignore[import-not-found]
    except ImportError:
        return

    installed_raw = getattr(agentforge_runtime, "__version__", None)
    if not installed_raw:
        return

    installed = _parse_major_minor(installed_raw)
    if installed is None:
        return

    cli_floor = __compatible_runtime__

    if installed[0] != cli_floor[0]:
        print(
            f"warning: agentforge-runtime major {installed_raw} does not match "
            f"the CLI's compatible major {cli_floor[0]}.x. Scaffolds emitted "
            f"by this CLI may import symbols that the installed runtime does "
            f"not expose. Consider `pip install -U agentforge-runtime`.",
            file=stream,
        )
        return

    if installed < cli_floor:
        print(
            f"warning: agentforge-runtime {installed_raw} is older than this "
            f"CLI's floor {cli_floor[0]}.{cli_floor[1]}. Some emitted modules "
            f"may reference symbols that did not exist in the installed runtime.",
            file=stream,
        )
