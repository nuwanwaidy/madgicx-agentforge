"""Agent base class + registry — extracted from the CLI templates in B1."""

from .base_agent import BaseAgent
from .registry import AgentRegistry

__all__ = ["BaseAgent", "AgentRegistry"]
