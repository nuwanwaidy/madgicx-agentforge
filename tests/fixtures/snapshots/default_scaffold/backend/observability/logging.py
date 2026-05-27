"""Logging for full_featured_project — wired through agentforge_runtime.observability.

This module is a thin shell. The JSON formatter, RequestContext, and
log helpers live in agentforge_runtime.observability so projects can
pip-upgrade for fixes without regenerating the scaffold.
"""
from agentforge_runtime.observability import (
    JsonFormatter,
    RequestContext,
    configure_logging,
    get_logger,
    log_execution_time,
    log_function_call,
    log_with_props,
)

# Configure logging at import time so any module that imports get_logger
# from this module Just Works.
configure_logging(
    project_name="full_featured_project",
    context_fields=["request_id", "user_id", "session_id", "tenant_id", "trace_id"],
    structured=False,
)

__all__ = [
    "JsonFormatter",
    "RequestContext",
    "get_logger",
    "log_execution_time",
    "log_function_call",
    "log_with_props",
]