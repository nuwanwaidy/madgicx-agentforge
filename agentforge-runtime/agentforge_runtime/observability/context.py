"""Per-request context propagation for AgentForge-scaffolded projects.

RequestContext stores per-request values in contextvars so handlers + log
formatters + tracing wrappers can access them without threading the values
through every call. Field names are not hardcoded — projects pass the field
list at startup via ``configure_request_context(field_names)``.
"""
from __future__ import annotations

import contextvars
import uuid
from typing import Any, Iterable, Optional


_FIELDS: dict[str, contextvars.ContextVar[Any]] = {}
_ADDITIONAL: contextvars.ContextVar[dict[str, Any]] = contextvars.ContextVar(
    "request_additional_context", default={}
)


def configure_request_context(field_names: Iterable[str]) -> None:
    """Declare the set of per-request fields this project tracks.

    Idempotent. Always includes ``request_id`` regardless of what the caller
    passes. Existing values are preserved across re-configuration so calling
    this twice at startup is safe.
    """
    global _FIELDS
    names = set(field_names) | {"request_id"}
    for name in names:
        if name not in _FIELDS:
            _FIELDS[name] = contextvars.ContextVar(f"request_{name}", default=None)


class RequestContext:
    """Read/write the current request's context values.

    All methods are classmethods; the context lives in contextvars so each
    request gets an isolated view automatically under asyncio / threadpool.
    """

    @classmethod
    def declared_fields(cls) -> tuple[str, ...]:
        return tuple(sorted(_FIELDS))

    @classmethod
    def get(cls, name: str) -> Any:
        var = _FIELDS.get(name)
        return var.get() if var is not None else None

    @classmethod
    def set(cls, name: str, value: Any) -> None:
        if name not in _FIELDS:
            # Auto-declare so projects that haven't called configure_request_context
            # explicitly still work.
            _FIELDS[name] = contextvars.ContextVar(f"request_{name}", default=None)
        _FIELDS[name].set(value)

    @classmethod
    def get_request_id(cls) -> str:
        """Return the current request_id, generating + setting one if absent."""
        var = _FIELDS.get("request_id")
        if var is None:
            configure_request_context(["request_id"])
            var = _FIELDS["request_id"]
        value = var.get()
        if not value:
            value = str(uuid.uuid4())
            var.set(value)
        return value

    @classmethod
    def set_request_id(cls, value: Optional[str] = None) -> str:
        """Set the current request_id, generating a UUID4 when value is None.

        Returns the value that was set so middleware can include it in
        response headers.
        """
        if value is None:
            value = str(uuid.uuid4())
        cls.set("request_id", value)
        return value

    @classmethod
    def get_all_context(cls) -> dict[str, Any]:
        """Return all declared fields whose value is set, plus any additional context."""
        out: dict[str, Any] = {}
        for name, var in _FIELDS.items():
            value = var.get()
            if value is not None:
                out[name] = value
        extra = _ADDITIONAL.get()
        if extra:
            out.update(extra)
        return out

    @classmethod
    def add_context(cls, **values: Any) -> None:
        """Merge ad-hoc fields into the current request's context."""
        current = dict(_ADDITIONAL.get())
        current.update(values)
        _ADDITIONAL.set(current)

    @classmethod
    def clear(cls) -> None:
        """Reset every declared field + additional context on the current request."""
        for var in _FIELDS.values():
            var.set(None)
        _ADDITIONAL.set({})

    def __class_getitem__(cls, name: str) -> Any:  # pragma: no cover - convenience only
        return cls.get(name)


def _dynamic_field_accessor(name: str) -> Any:
    """Resolve ``RequestContext.get_<field>`` / ``set_<field>`` calls dynamically.

    Provides backwards compatibility with scaffolded projects that were generated
    against the per-field-method API (``RequestContext.get_user_id()``).
    """
    if name.startswith("get_"):
        field = name[4:]

        def getter() -> Any:
            return RequestContext.get(field)

        return getter
    if name.startswith("set_"):
        field = name[4:]

        def setter(value: Any) -> None:
            RequestContext.set(field, value)

        return setter
    raise AttributeError(name)


class _RequestContextMeta(type):
    def __getattr__(cls, name: str) -> Any:
        try:
            return _dynamic_field_accessor(name)
        except AttributeError:
            raise AttributeError(f"RequestContext has no attribute {name!r}") from None


# Re-declare RequestContext with the metaclass so dynamic attribute lookup works.
RequestContext = _RequestContextMeta("RequestContext", (RequestContext,), {})  # type: ignore[assignment,misc]

