"""
agentforge - CLI tool for scaffolding production-grade agentic Python projects.
"""

__version__ = "0.1.0"

# Minimum agentforge-runtime major.minor this CLI is compatible with. Scaffolded
# projects are emitted against this floor; `agentforge new` warns when the
# installed runtime is older. Lockstep major (1.x CLI <-> 1.y runtime); minors
# can drift independently within a major. See agentforge-runtime/UPGRADE.md.
__compatible_runtime__: tuple[int, int] = (0, 1)
