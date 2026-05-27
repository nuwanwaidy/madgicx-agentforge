"""Smoke tests for runtime security modules."""
import pytest

from agentforge_runtime.security.prompt_secret_scanner import (
    SecretLeakError,
    scan_prompt_for_secrets,
)
from agentforge_runtime.security.sanitizer import pseudonymize_ip, sanitize_for_log


def test_scanner_catches_openai_key() -> None:
    with pytest.raises(SecretLeakError):
        scan_prompt_for_secrets("Here is a key sk-abcdefghijklmnopqrstuvwxyz1234")


def test_scanner_clean_prompt_returns_none() -> None:
    assert scan_prompt_for_secrets("How is the weather today?") is None


def test_sanitize_strips_control_chars() -> None:
    assert sanitize_for_log("hi\x00there") == "hi there"


def test_pseudonymize_ipv4_masks_last_octet() -> None:
    assert pseudonymize_ip("192.168.1.5") == "192.168.1.xxx"


def test_pseudonymize_unknown_returns_placeholder() -> None:
    assert pseudonymize_ip("") == "[unknown]"
    assert pseudonymize_ip("unknown") == "[unknown]"
