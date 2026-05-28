"""agentforge-runtime — runtime library for AgentForge-scaffolded projects."""

__version__ = "0.1.3"

# Minimum CLI major this runtime expects. Read by the scaffold-time compatibility
# check (B3); a CLI older than this should refuse to scaffold against this runtime.
__compatible_cli__: tuple[int, int] = (0, 1)
