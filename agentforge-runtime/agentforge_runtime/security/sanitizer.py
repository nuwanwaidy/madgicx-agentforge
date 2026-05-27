"""Input sanitization utilities for safe logging and data output.

Provides:
    sanitize_for_log() — strips control characters / ANSI codes that enable
                          log-injection attacks
    pseudonymize_ip()  — replaces identifying octets with a safe placeholder
                          to protect user privacy in log files
"""
import hashlib
import re
from typing import Any


def sanitize_for_log(value: Any) -> str:
    """Remove characters that could be used for log-injection attacks."""
    if not isinstance(value, str):
        value = str(value)
    value = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", value)
    value = re.sub(r"[\r\n\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", value)
    return value


def pseudonymize_ip(ip: str) -> str:
    """Pseudonymize an IP address before writing it to log files."""
    if not ip or ip.strip() in ("", "unknown"):
        return "[unknown]"
    try:
        parts = ip.split(".")
        if len(parts) == 4 and all(
            p.isdigit() and 0 <= int(p) <= 255 for p in parts
        ):
            return f"{parts[0]}.{parts[1]}.{parts[2]}.xxx"
        digest = hashlib.sha256(ip.encode()).hexdigest()[:8]
        return f"[ip:{digest}]"
    except Exception:
        return "[unknown]"
