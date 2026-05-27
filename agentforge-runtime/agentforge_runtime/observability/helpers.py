"""Project-agnostic observability primitives.

JsonFormatter integrates with RequestContext (see context.py) so per-request
fields flow into every log line automatically. Configure context fields at
startup via ``configure_logging``.
"""
from __future__ import annotations

import functools
import json
import logging
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Callable, Generator, Iterable, Mapping, Optional, TypeVar

from .context import RequestContext, configure_request_context

F = TypeVar("F", bound=Callable[..., Any])


class JsonFormatter(logging.Formatter):
    """Format log records as JSON objects.

    The formatter is intentionally minimal — it serialises timestamp, level,
    logger name, message, module, function, line, optional exception, and any
    ``props`` dict attached to the record. Per-request context (request_id,
    user_id, etc.) is the caller's responsibility: attach via ``props`` or
    extend this class.
    """

    def format(self, record: logging.LogRecord) -> str:  # noqa: D401
        log_record: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        ctx = RequestContext.get_all_context()
        if ctx:
            log_record.update(ctx)
        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)
        props = getattr(record, "props", None)
        if isinstance(props, Mapping):
            log_record.update(props)
        return json.dumps(log_record)


@contextmanager
def log_execution_time(
    logger: logging.Logger, operation_name: str
) -> Generator[None, None, None]:
    """Yield, then emit a single ``info`` log line with the elapsed milliseconds."""
    start = time.time()
    try:
        yield
    finally:
        elapsed_ms = round((time.time() - start) * 1000.0, 2)
        logger.info(
            "%s completed in %.2fms", operation_name, elapsed_ms,
            extra={"props": {"operation": operation_name, "execution_time_ms": elapsed_ms}},
        )


def log_with_props(
    logger: logging.Logger,
    level: str,
    message: str,
    **props: Any,
) -> None:
    """Emit a log record at ``level`` with ``props`` attached as the record's props dict.

    The JsonFormatter picks up ``record.props`` and merges it into the JSON
    output. Stdlib formatters ignore it (the message field still renders).
    """
    log_fn = getattr(logger, level.lower(), logger.info)
    exc_info = props.pop("exc_info", False)
    log_fn(message, exc_info=exc_info, extra={"props": props})


def log_function_call(logger: Optional[logging.Logger] = None) -> Callable[[F], F]:
    """Decorator that logs entry, exit, and duration of a function call."""
    def decorator(func: F) -> F:
        _logger = logger or logging.getLogger(func.__module__)

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.time()
            _logger.debug("entering %s", func.__qualname__)
            try:
                result = func(*args, **kwargs)
                elapsed_ms = round((time.time() - start) * 1000.0, 2)
                _logger.debug(
                    "exiting %s in %.2fms", func.__qualname__, elapsed_ms,
                    extra={"props": {"execution_time_ms": elapsed_ms}},
                )
                return result
            except Exception:
                _logger.exception("error in %s", func.__qualname__)
                raise

        return wrapper  # type: ignore[return-value]

    return decorator


def configure_logging(
    project_name: str,
    *,
    context_fields: Iterable[str] = ("request_id",),
    log_level: str = "INFO",
    structured: bool = True,
    log_file_path: Optional[str] = None,
) -> None:
    """Configure stdlib logging for the calling project.

    Idempotent. Wires JsonFormatter (structured=True) or a plain Formatter
    (structured=False) onto the root logger, registers RequestContext field
    names so they appear in every JSON log record automatically.

    Call once at process start from the scaffolded ``observability.logging``
    module's body; pass per-project values.
    """
    configure_request_context(context_fields)
    root = logging.getLogger()
    root.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    # Replace any handlers we previously installed (idempotency).
    for h in list(root.handlers):
        if getattr(h, "_agentforge_runtime", False):
            root.removeHandler(h)

    handler: logging.Handler = logging.StreamHandler(sys.stdout)
    if structured:
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
    handler._agentforge_runtime = True  # type: ignore[attr-defined]
    root.addHandler(handler)

    if log_file_path:
        fh = logging.FileHandler(log_file_path)
        fh.setFormatter(JsonFormatter() if structured else logging.Formatter())
        fh._agentforge_runtime = True  # type: ignore[attr-defined]
        root.addHandler(fh)

    # Make project_name discoverable for log-line introspection downstream.
    root.info("logging_configured", extra={"props": {"project": project_name}})


def get_logger(name: str, log_level: Optional[int] = None) -> logging.Logger:
    """Return a stdlib logger; raises the level only if explicitly provided."""
    logger = logging.getLogger(name)
    if log_level is not None:
        logger.setLevel(log_level)
    return logger


def noop_observe(*_args: Any, **_kwargs: Any) -> Callable[[F], F]:
    """Decorator replacement for langfuse.observe when tracing is disabled.

    Preserves the wrapped function's signature, behaviour, and ``functools.wraps``
    metadata. Accepts arbitrary positional / keyword args so call sites that use
    ``@observe(name="...")`` keep working without code changes.
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            return func(*args, **kwargs)

        return wrapper  # type: ignore[return-value]

    return decorator
