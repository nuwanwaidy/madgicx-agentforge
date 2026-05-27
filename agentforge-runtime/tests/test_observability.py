"""Smoke tests for runtime observability primitives."""
import json
import logging
import re

import pytest

from agentforge_runtime.observability import (
    JsonFormatter,
    log_execution_time,
    log_function_call,
    log_with_props,
    noop_observe,
)


def test_json_formatter_emits_required_fields() -> None:
    record = logging.LogRecord(
        name="t", level=logging.INFO, pathname="x.py", lineno=10,
        msg="hello", args=(), exc_info=None, func="fn",
    )
    out = json.loads(JsonFormatter().format(record))
    assert out["level"] == "INFO"
    assert out["logger"] == "t"
    assert out["message"] == "hello"


def test_log_with_props_attaches_props(caplog: pytest.LogCaptureFixture) -> None:
    logger = logging.getLogger("test.log_with_props")
    with caplog.at_level(logging.INFO, logger="test.log_with_props"):
        log_with_props(logger, "info", "hi", foo="bar")
    rec = caplog.records[-1]
    assert rec.message == "hi"
    assert rec.props == {"foo": "bar"}  # type: ignore[attr-defined]


def test_log_execution_time_emits_elapsed(caplog: pytest.LogCaptureFixture) -> None:
    logger = logging.getLogger("test.execution_time")
    with caplog.at_level(logging.INFO, logger="test.execution_time"):
        with log_execution_time(logger, "op"):
            pass
    msg = caplog.records[-1].getMessage()
    assert "op completed in" in msg
    assert re.search(r"\d+\.\d+ms", msg)


def test_log_function_call_decorator_wraps() -> None:
    @log_function_call()
    def square(x: int) -> int:
        return x * x

    assert square(5) == 25
    assert square.__name__ == "square"


def test_noop_observe_passes_through_args_and_kwargs() -> None:
    @noop_observe(name="ignored")
    def fn(a: int, b: int = 2) -> int:
        return a + b

    assert fn(1) == 3
    assert fn(1, b=10) == 11
    assert fn.__name__ == "fn"
