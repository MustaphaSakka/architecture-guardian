"""Redaction of common secret patterns before log records are formatted."""

from __future__ import annotations

import logging
import re

_REDACTED = "[REDACTED]"

_GENERIC_SECRET_PATTERN = re.compile(
    r"(?i)\b(api[_-]?key|token|secret|password)\b\s*[=:]\s*[^\s,;]+"
)
_ENV_SECRET_PATTERN = re.compile(
    r"(?i)\b[A-Z0-9_]*(?:API[_-]?KEY|TOKEN|SECRET|PASSWORD)\b\s*[=:]\s*[^\s,;]+"
)
_AUTHORIZATION_PATTERN = re.compile(r"(?i)\bauthorization\b\s*[=:]\s*(?:bearer\s+)?[^\s,;]+")
_BEARER_PATTERN = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/-]{8,}")
_ANTHROPIC_KEY_PATTERN = re.compile(r"\bsk-ant-[A-Za-z0-9_-]{8,}\b")


def _replace_generic_secret(match: re.Match[str]) -> str:
    return f"{match.group(1)}={_REDACTED}"


def _replace_env_secret(match: re.Match[str]) -> str:
    name = match.group(0).split("=", 1)[0].split(":", 1)[0].strip()
    return f"{name}={_REDACTED}"


def redact_sensitive_data(message: str) -> str:
    """Return the message with common credential patterns replaced."""
    redacted = _ENV_SECRET_PATTERN.sub(_replace_env_secret, message)
    redacted = _GENERIC_SECRET_PATTERN.sub(_replace_generic_secret, redacted)
    redacted = _AUTHORIZATION_PATTERN.sub(f"Authorization={_REDACTED}", redacted)
    redacted = _BEARER_PATTERN.sub(f"Bearer {_REDACTED}", redacted)
    return _ANTHROPIC_KEY_PATTERN.sub(_REDACTED, redacted)


class SensitiveDataFilter(logging.Filter):
    """Logging filter that redacts secrets from formatted messages."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        redacted = redact_sensitive_data(message)
        if redacted != message:
            record.msg = redacted
            record.args = ()
        return True
