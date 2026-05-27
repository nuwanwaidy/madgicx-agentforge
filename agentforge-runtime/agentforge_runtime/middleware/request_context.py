"""Starlette/FastAPI middleware that populates RequestContext per request.

Returns an ASGI middleware class compatible with both Starlette's
``app.add_middleware`` and FastAPI's middleware decorators. Header names are
configurable so projects with custom routing layers can map their own
``X-User-Id`` / ``X-Tenant-Id`` style headers without subclassing.
"""
from __future__ import annotations

import logging
import time
import uuid
from typing import Any, Awaitable, Callable, Mapping, Optional

from ..observability.context import RequestContext

logger = logging.getLogger(__name__)


def make_request_context_middleware(
    *,
    header_to_field: Optional[Mapping[str, str]] = None,
    request_id_header: str = "x-request-id",
    log_request_summary: bool = True,
) -> type:
    """Return a Starlette-compatible ASGI middleware class.

    Args:
        header_to_field: Optional mapping of inbound HTTP header (lowercased)
            to RequestContext field name. Example::

                {"x-user-id": "user_id", "x-tenant-id": "tenant_id"}
        request_id_header: Header name carrying the incoming request_id. If
            absent on the request, a UUID4 is generated.
        log_request_summary: When True, emits an INFO log on each response
            with method, path, status, and elapsed_ms.
    """
    mapping = {k.lower(): v for k, v in (header_to_field or {}).items()}

    class RequestContextMiddleware:
        def __init__(self, app: Callable[..., Awaitable[Any]]) -> None:
            self.app = app

        async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
            if scope.get("type") != "http":
                await self.app(scope, receive, send)
                return

            headers = {k.decode("latin-1").lower(): v.decode("latin-1")
                       for k, v in scope.get("headers", [])}
            request_id = headers.get(request_id_header) or str(uuid.uuid4())
            RequestContext.clear()
            RequestContext.set_request_id(request_id)
            for header, field in mapping.items():
                if header in headers:
                    RequestContext.set(field, headers[header])

            start = time.time()
            status_holder = {"code": 0}

            async def _send(message: dict) -> None:
                if message["type"] == "http.response.start":
                    status_holder["code"] = message["status"]
                    headers_out = list(message.get("headers", []))
                    headers_out.append((b"x-request-id", request_id.encode("latin-1")))
                    message["headers"] = headers_out
                await send(message)

            try:
                await self.app(scope, receive, _send)
            finally:
                if log_request_summary:
                    elapsed_ms = round((time.time() - start) * 1000.0, 2)
                    logger.info(
                        "request",
                        extra={"props": {
                            "method": scope.get("method"),
                            "path": scope.get("path"),
                            "status": status_holder["code"],
                            "execution_time_ms": elapsed_ms,
                            "request_id": request_id,
                        }},
                    )

    return RequestContextMiddleware
