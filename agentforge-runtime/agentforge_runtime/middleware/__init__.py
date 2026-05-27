"""HTTP middleware primitives for AgentForge-scaffolded projects."""

from .request_context import make_request_context_middleware

__all__ = ["make_request_context_middleware"]
