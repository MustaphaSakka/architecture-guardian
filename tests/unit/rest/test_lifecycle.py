"""REST lifespan tests for observability shutdown."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from architecture_guardian.bootstrap import app as bootstrap_app
from architecture_guardian.bootstrap.app import create_application
from architecture_guardian.infrastructure.config import Settings
from tests.unit.observability.helpers import RecordingLifecycleObservability


def test_rest_lifespan_flushes_and_shuts_down(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observability = RecordingLifecycleObservability()
    calls: list[Settings] = []

    def factory(settings: Settings) -> RecordingLifecycleObservability:
        calls.append(settings)
        return observability

    monkeypatch.setattr(bootstrap_app, "create_observability", factory)
    app = create_application(Settings(_env_file=None, langfuse_enabled=False))

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200

    assert len(calls) == 1
    assert observability.calls == ["flush", "shutdown"]


def test_rest_lifespan_cleans_up_when_request_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observability = RecordingLifecycleObservability()
    monkeypatch.setattr(
        bootstrap_app,
        "create_observability",
        lambda settings: observability,
    )
    app = create_application(Settings(_env_file=None, langfuse_enabled=False))

    with pytest.raises(RuntimeError, match="request failed"), TestClient(app):
        raise RuntimeError("request failed")

    assert observability.calls == ["flush", "shutdown"]
