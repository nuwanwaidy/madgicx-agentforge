"""Tests for the RequestContext + middleware primitives."""
from __future__ import annotations

import asyncio

import pytest

from agentforge_runtime.middleware import make_request_context_middleware
from agentforge_runtime.observability import (
    RequestContext,
    configure_request_context,
)


@pytest.fixture(autouse=True)
def _reset_context():
    yield
    RequestContext.clear()


def test_configure_declares_fields() -> None:
    configure_request_context(["user_id", "tenant_id"])
    fields = RequestContext.declared_fields()
    assert "request_id" in fields
    assert "user_id" in fields
    assert "tenant_id" in fields


def test_set_and_get_field_round_trips() -> None:
    configure_request_context(["user_id"])
    RequestContext.set("user_id", "u-1")
    assert RequestContext.get("user_id") == "u-1"


def test_get_request_id_auto_generates() -> None:
    rid = RequestContext.get_request_id()
    assert rid
    assert RequestContext.get_request_id() == rid  # stable on repeat


def test_get_all_context_includes_only_set_fields() -> None:
    configure_request_context(["user_id", "tenant_id"])
    RequestContext.set("user_id", "u-1")
    ctx = RequestContext.get_all_context()
    assert ctx.get("user_id") == "u-1"
    assert "tenant_id" not in ctx


def test_add_context_merges_arbitrary_keys() -> None:
    RequestContext.add_context(custom_field="x")
    ctx = RequestContext.get_all_context()
    assert ctx.get("custom_field") == "x"


# ── Middleware ────────────────────────────────────────────────────────────────


def test_middleware_populates_request_id_from_header() -> None:
    Mw = make_request_context_middleware(log_request_summary=False)

    captured: dict[str, str] = {}

    async def app(scope, receive, send):
        captured["request_id"] = RequestContext.get_request_id()
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    mw = Mw(app)
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/x",
        "headers": [(b"x-request-id", b"r-99")],
    }
    sent: list = []

    async def send(msg):
        sent.append(msg)

    asyncio.run(mw(scope, lambda: None, send))
    assert captured["request_id"] == "r-99"
    response_start = next(m for m in sent if m["type"] == "http.response.start")
    assert any(h[0] == b"x-request-id" and h[1] == b"r-99" for h in response_start["headers"])


def test_middleware_maps_custom_headers_to_fields() -> None:
    Mw = make_request_context_middleware(
        header_to_field={"X-User-Id": "user_id"},
        log_request_summary=False,
    )
    captured: dict[str, str] = {}

    async def app(scope, receive, send):
        captured["user_id"] = RequestContext.get("user_id")
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    mw = Mw(app)
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/x",
        "headers": [(b"x-user-id", b"alice")],
    }

    async def send(_m):
        return None

    asyncio.run(mw(scope, lambda: None, send))
    assert captured["user_id"] == "alice"
