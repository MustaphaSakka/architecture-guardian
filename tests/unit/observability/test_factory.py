"""Unit tests for the observability composition factory."""

from __future__ import annotations

import logging

import pytest

from architecture_guardian.application.services import NullObservability
from architecture_guardian.bootstrap.observability import create_observability
from architecture_guardian.infrastructure.config import Settings
from architecture_guardian.infrastructure.observability import LangfuseObservability
from tests.unit.observability.helpers import FakeClient


def _settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "langfuse_enabled": False,
        "langfuse_public_key": "pk-lf-test",
        "langfuse_secret_key": "sk-lf-test",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)  # type: ignore[arg-type]


def test_disabled_returns_null_observability() -> None:
    calls: list[Settings] = []

    def factory(settings: Settings) -> FakeClient:
        calls.append(settings)
        return FakeClient()

    result = create_observability(
        _settings(langfuse_enabled=False),
        client_factory=factory,
    )

    assert isinstance(result, NullObservability)
    assert calls == []


def test_missing_credentials_return_null_observability() -> None:
    result = create_observability(
        _settings(langfuse_public_key=None),
        client_factory=lambda settings: FakeClient(),
    )

    assert isinstance(result, NullObservability)


def test_blank_credentials_return_null_observability() -> None:
    result = create_observability(
        _settings(langfuse_public_key="   "),
        client_factory=lambda settings: FakeClient(),
    )

    assert isinstance(result, NullObservability)


def test_enabled_with_credentials_builds_langfuse_observability() -> None:
    calls: list[Settings] = []
    settings = _settings(langfuse_enabled=True)

    def factory(received: Settings) -> FakeClient:
        calls.append(received)
        return FakeClient()

    result = create_observability(settings, client_factory=factory)

    assert isinstance(result, LangfuseObservability)
    assert calls == [settings]


def test_client_initialization_failure_returns_null_observability() -> None:
    def failing_factory(settings: Settings) -> FakeClient:
        raise RuntimeError("cannot initialize")

    result = create_observability(
        _settings(langfuse_enabled=True),
        client_factory=failing_factory,
    )

    assert isinstance(result, NullObservability)


def test_missing_credentials_warning_does_not_leak_values(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.WARNING):
        result = create_observability(
            _settings(
                langfuse_enabled=True,
                langfuse_public_key="pk-lf-super-secret",
                langfuse_secret_key=None,
            ),
            client_factory=lambda settings: FakeClient(),
        )

    assert isinstance(result, NullObservability)
    assert "Langfuse tracing disabled" in caplog.text
    assert "pk-lf-super-secret" not in caplog.text
