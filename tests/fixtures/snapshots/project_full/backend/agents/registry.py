"""AgentRegistry — re-exported from agentforge_runtime.agents.registry.

VALID_INTENTS stays here because its value depends on this project's agents.
"""
from agentforge_runtime.agents.registry import AgentRegistry

__all__ = ["AgentRegistry", "VALID_INTENTS"]

# Valid intents for query_router_node.py
VALID_INTENTS = ['data', 'analytics']