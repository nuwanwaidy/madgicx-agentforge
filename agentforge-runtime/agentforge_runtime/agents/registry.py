"""AgentRegistry — auto-discovery and registration for AgentForge agents.

The per-project `VALID_INTENTS` constant is intentionally NOT defined here;
it stays in the scaffolded `agents/registry.py` because its value depends on
the project's agent configuration.
"""
from typing import Callable, Dict, Type, TypeVar

import structlog

from .base_agent import BaseAgent

logger = structlog.get_logger(__name__)

T = TypeVar("T", bound=BaseAgent)


class AgentRegistry:
    """Registry for agent classes with auto-discovery.

    Usage:
        @AgentRegistry.register("sql")
        class SQLAgent(BaseAgent):
            ...
    """

    _registry: Dict[str, Type[BaseAgent]] = {}

    @classmethod
    def register(cls, key: str) -> Callable[[Type[T]], Type[T]]:
        def decorator(agent_cls: Type[T]) -> Type[T]:
            if key in cls._registry:
                logger.warning("agent_key_already_registered", key=key)
            cls._registry[key] = agent_cls
            logger.info("agent_registered", key=key, cls=agent_cls.__name__)
            return agent_cls

        return decorator

    @classmethod
    def get(cls, key: str) -> Type[BaseAgent]:
        if key not in cls._registry:
            valid_keys = ", ".join(cls._registry.keys())
            raise ValueError(f"Agent key '{key}' not found. Valid keys: {valid_keys}")
        return cls._registry[key]

    @classmethod
    def create(cls, key: str) -> BaseAgent:
        return cls.get(key)()

    @classmethod
    def get_all_keys(cls) -> list[str]:
        return list(cls._registry.keys())
