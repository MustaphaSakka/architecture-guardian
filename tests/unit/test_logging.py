"""Unit tests for logging configuration and secret redaction."""

from __future__ import annotations

import io
import logging

from architecture_guardian.infrastructure.logging import (
    SensitiveDataFilter,
    configure_logging,
    redact_sensitive_data,
)

_HANDLER_MARKER = "_architecture_guardian_handler"


def test_redact_generic_secret() -> None:
    assert redact_sensitive_data("api_key=super-secret-value") == "api_key=[REDACTED]"
    assert redact_sensitive_data("password: hunter2") == "password=[REDACTED]"


def test_redact_authorization_header() -> None:
    assert redact_sensitive_data("Authorization: Bearer abc123def456") == "Authorization=[REDACTED]"


def test_redact_anthropic_api_key() -> None:
    assert redact_sensitive_data("key=sk-ant-abcdefgh12345678") == "key=[REDACTED]"


def test_redact_prefixed_environment_secret() -> None:
    assert (
        redact_sensitive_data("OPENCODE_API_KEY=opencode-secret-value")
        == "OPENCODE_API_KEY=[REDACTED]"
    )
    assert (
        redact_sensitive_data("GUARDIAN_AI_TOKEN: another-secret") == "GUARDIAN_AI_TOKEN=[REDACTED]"
    )


def test_filter_redacts_formatted_record() -> None:
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="token=%s",
        args=("abc123",),
        exc_info=None,
    )

    assert SensitiveDataFilter().filter(record) is True
    assert record.getMessage() == "token=[REDACTED]"


def test_configure_logging_is_idempotent() -> None:
    stream = io.StringIO()

    configure_logging("INFO", stream)
    handlers = [
        handler
        for handler in logging.getLogger().handlers
        if getattr(handler, _HANDLER_MARKER, False)
    ]
    assert len(handlers) == 1

    configure_logging("DEBUG", stream)
    handlers_after = [
        handler
        for handler in logging.getLogger().handlers
        if getattr(handler, _HANDLER_MARKER, False)
    ]
    assert len(handlers_after) == 1
    assert handlers_after[0].level == logging.DEBUG


def test_configured_handler_redacts_secrets() -> None:
    stream = io.StringIO()
    configure_logging("INFO", stream)

    logging.getLogger("tests.logging").info("api_key=top-secret-value")

    output = stream.getvalue()
    assert "top-secret-value" not in output
    assert "[REDACTED]" in output
