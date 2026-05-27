"""Langfuse tracing primitives — runtime-agnostic of the project's workflow.

Scaffolded projects call ``configure_langfuse`` at startup and pass their
compiled LangGraph workflow to ``make_traced_runner``. The runner returns a
callable that invokes the workflow under Langfuse + OpenTelemetry attribute
propagation, with RequestContext fields flowing through as tags.

Both functions degrade gracefully: when Langfuse is not installed or not
configured, ``configure_langfuse`` is a no-op and ``make_traced_runner``
returns a plain workflow-invocation wrapper.
"""
from __future__ import annotations

import functools
import logging
import time
from typing import Any, Callable, Iterable, Optional

from .context import RequestContext
from .helpers import log_with_props, noop_observe

logger = logging.getLogger(__name__)

_LANGFUSE_CLIENT: Any = None


def configure_langfuse(
    public_key: Optional[str] = None,
    secret_key: Optional[str] = None,
    host: Optional[str] = None,
) -> Any:
    """Initialise the Langfuse client. Returns the client (or None on no-op).

    Safe to call multiple times. Returns the same client instance on repeat
    calls. When langfuse is not installed or required keys are absent,
    returns None and logs a single debug line.
    """
    global _LANGFUSE_CLIENT
    if _LANGFUSE_CLIENT is not None:
        return _LANGFUSE_CLIENT
    if not (public_key and secret_key):
        logger.debug("langfuse not configured — missing public/secret key")
        return None
    try:
        from langfuse import Langfuse  # type: ignore[import-not-found]
    except Exception:  # noqa: BLE001
        logger.debug("langfuse not installed — tracing disabled")
        return None
    _LANGFUSE_CLIENT = Langfuse(public_key=public_key, secret_key=secret_key, host=host)
    return _LANGFUSE_CLIENT


def _resolve_observe() -> Callable[..., Callable[..., Any]]:
    """Return langfuse.observe when available; otherwise the noop replacement."""
    try:
        from langfuse import observe  # type: ignore[import-not-found]
        return observe
    except Exception:  # noqa: BLE001
        return noop_observe


def make_traced_runner(
    workflow_getter: Callable[[], Any],
    *,
    project_name: str,
    propagate_fields: Iterable[str] = ("request_id",),
) -> Callable[[str], Any]:
    """Return a ``trace_agent_run(query)`` callable.

    Each invocation:
      1. Resolves the workflow via ``workflow_getter()`` (lazy to avoid circular
         imports at module-import time).
      2. Captures RequestContext fields into Langfuse trace tags.
      3. Invokes the workflow with the query and returns its result.

    When Langfuse is not configured, the runner simply invokes the workflow
    and emits structured INFO logs at start/end with elapsed milliseconds.
    """
    observe = _resolve_observe()

    @observe(name=f"{project_name} Query")
    def trace_agent_run(query: str) -> Any:
        request_id = RequestContext.get_request_id()
        log_with_props(
            logger, "info", "agent_run_start",
            query_length=len(query), request_id=request_id,
        )

        tags = {"request_id": request_id}
        for field in propagate_fields:
            if field == "request_id":
                continue
            value = RequestContext.get(field)
            if value:
                tags[field] = value

        start = time.time()
        try:
            workflow = workflow_getter()
            _try_propagate(tags)
            result = workflow.invoke({"query": query})
            elapsed_ms = round((time.time() - start) * 1000.0, 2)
            log_with_props(
                logger, "info", "agent_run_complete",
                execution_time_ms=elapsed_ms, request_id=request_id,
            )
            return result
        except Exception as exc:
            elapsed_ms = round((time.time() - start) * 1000.0, 2)
            log_with_props(
                logger, "error", "agent_run_failed",
                error=str(exc), execution_time_ms=elapsed_ms,
                request_id=request_id, exc_info=True,
            )
            raise

    return trace_agent_run


def _try_propagate(tags: dict[str, Any]) -> None:
    """Best-effort: attach tags to the current Langfuse / OpenTelemetry span.

    Soft-fails when langfuse/opentelemetry are not installed.
    """
    try:
        from langfuse import propagate_attributes  # type: ignore[import-not-found]
        propagate_attributes(tags=tags).__enter__()  # noqa: PLE1101
    except Exception:  # noqa: BLE001
        pass
    try:
        from opentelemetry import trace  # type: ignore[import-not-found]
        span = trace.get_current_span()
        for k, v in tags.items():
            try:
                span.set_attribute(k, str(v))
            except Exception:  # noqa: BLE001,PERF203
                pass
    except Exception:  # noqa: BLE001
        pass
