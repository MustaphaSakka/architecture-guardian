"""REST integration tests with the real Structurizr WAR and Java."""

from __future__ import annotations

import shutil
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from architecture_guardian.bootstrap import create_application
from architecture_guardian.infrastructure.config import Settings

_SETTINGS = Settings()
_WAR = _SETTINGS.structurizr_war_path.resolve()

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not _WAR.is_file() or shutil.which("java") is None,
        reason="Structurizr WAR or Java is not available",
    ),
]

_BASE = "/api/v1/architectures"


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    app = create_application(Settings())
    with TestClient(app) as test_client:
        yield test_client


def test_load_workspace_returns_c4_summary(client: TestClient) -> None:
    response = client.post(f"{_BASE}/load", json={"workspace_path": "workspace.dsl"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["analysis_type"] == "load"
    assert payload["architecture"]["name"] == "Gestion des Interventions"
    assert payload["architecture"]["counts"]["elements"] == 22
    assert payload["architecture"]["counts"]["relationships"] == 20
    assert payload["structurizr_version"] == "2026.09.19"
    assert payload["deterministic_validation"] is None


def test_evaluate_compliant_workspace_passes(client: TestClient) -> None:
    response = client.post(
        f"{_BASE}/evaluate",
        json={"workspace_path": "workspace.dsl"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["deterministic_validation"]["quality_gate"]["status"] == "PASS"
    assert payload["deterministic_validation"]["summary"]["rules_evaluated"] == 7
    assert payload["ai_analysis"] is None


def test_evaluate_non_compliant_workspace_returns_200_with_gate_fail(
    client: TestClient,
) -> None:
    response = client.post(
        f"{_BASE}/evaluate",
        json={"workspace_path": "examples/interventions-non-compliant.dsl"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["deterministic_validation"]["quality_gate"]["status"] == "FAIL"


def test_analyze_no_ai_returns_m3_and_skipped_m4(client: TestClient) -> None:
    response = client.post(
        f"{_BASE}/analyze",
        json={"workspace_path": "workspace.dsl", "enable_ai": False},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["deterministic_validation"]["quality_gate"]["status"] == "PASS"
    assert payload["ai_analysis"]["status"] == "SKIPPED"
    assert payload["ai_analysis"]["error_code"] == "AI_DISABLED"


def test_traversal_path_is_rejected_by_the_real_loader(client: TestClient) -> None:
    response = client.post(
        f"{_BASE}/load",
        json={"workspace_path": "../intervention.dsl"},
    )

    assert response.status_code == 403
    assert response.json()["code"] == "WORKSPACE_PATH_NOT_ALLOWED"


def test_missing_workspace_returns_404_through_the_real_loader(
    client: TestClient,
) -> None:
    response = client.post(
        f"{_BASE}/load",
        json={"workspace_path": "missing.dsl"},
    )

    assert response.status_code == 404
    assert response.json()["code"] == "WORKSPACE_NOT_FOUND"
