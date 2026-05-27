"""Observability primitives shared across AgentForge-scaffolded projects.

The full RequestContext / logging configuration / Langfuse client wiring stays
in scaffolded code because it depends on per-project context fields and
workflow imports. This module exposes only the project-agnostic pieces:
JSON formatter, timing context manager, structured-log helper, and a no-op
``observe`` decorator for the tracing-disabled fallback path.
"""

from .context import RequestContext, configure_request_context
from .helpers import (
    JsonFormatter,
    configure_logging,
    get_logger,
    log_execution_time,
    log_function_call,
    log_with_props,
    noop_observe,
)

__all__ = [
    "JsonFormatter",
    "RequestContext",
    "configure_logging",
    "configure_request_context",
    "get_logger",
    "log_execution_time",
    "log_function_call",
    "log_with_props",
    "noop_observe",
]
