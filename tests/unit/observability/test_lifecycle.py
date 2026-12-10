"""Tests for the shared observability shutdown sequence."""

from __future__ import annotations

from architecture_guardian.application.services import shutdown_observability
from tests.unit.observability.helpers import RecordingLifecycleObservability


def test_shutdown_flushes_then_shuts_down() -> None:
    observability = RecordingLifecycleObservability()

    shutdown_observability(observability)

    assert observability.calls == ["flush", "shutdown"]
    assert observability.flush_calls == 1
    assert observability.shutdown_calls == 1


def test_flush_failure_does_not_prevent_shutdown() -> None:
    observability = RecordingLifecycleObservability(fail_flush=True)

    shutdown_observability(observability)

    assert observability.calls == ["flush", "shutdown"]
    assert observability.shutdown_calls == 1


def test_shutdown_failure_is_isolated() -> None:
    observability = RecordingLifecycleObservability(fail_shutdown=True)

    shutdown_observability(observability)

    assert observability.flush_calls == 1
    assert observability.shutdown_calls == 1
