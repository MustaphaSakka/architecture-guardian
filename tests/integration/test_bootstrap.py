"""Integration test for the composition root."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from architecture_guardian.bootstrap import create_application
from architecture_guardian.infrastructure.config import Settings


def test_create_application_uses_settings(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    settings = Settings(
        app_name="custom-app",
        app_version="9.9.9",
        environment="test",
        log_level="INFO",
        host="127.0.0.1",
        port=8000,
    )

    app = create_application(settings)

    with TestClient(app) as client:
        response = client.get("/health")

    assert app.title == "custom-app"
    assert hasattr(app.state, "load_architecture")
    assert hasattr(app.state, "evaluate_architecture")
    assert hasattr(app.state, "analyze_architecture")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "application": "custom-app",
        "version": "9.9.9",
        "environment": "test",
    }
