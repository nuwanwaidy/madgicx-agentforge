"""Tracing for full_featured_project — wired through agentforge_runtime.observability.tracing.

The Langfuse client, trace tag propagation, and OpenTelemetry attribute
hand-off live in the runtime. This module configures the client at import
time (when tracing is enabled) and exposes ``trace_agent_run(query)`` which
invokes the project's compiled workflow graph.
"""
import os

from dotenv import load_dotenv
from agentforge_runtime.observability.tracing import (
    configure_langfuse,
    make_traced_runner,
)

load_dotenv()

configure_langfuse(
    public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
    secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST"),
)


def _get_workflow():
    # Lazy import avoids a circular dep with graph.workflow at module-import time.
    from backend.graph.workflow import get_workflow
    return get_workflow()


trace_agent_run = make_traced_runner(
    _get_workflow,
    project_name="full_featured_project",
    propagate_fields=["request_id", "user_id", "session_id", "tenant_id", "trace_id"],
)
