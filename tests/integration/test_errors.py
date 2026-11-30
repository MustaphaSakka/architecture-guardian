"""Integration tests for centralized REST error handling."""

from __future__ import annotations

from fastapi.testclient import TestClient

from architecture_guardian.application.dto import ApplicationInfo
from architecture_guardian.interfaces.rest import create_rest_app


def test_unknown_route_returns_problem_details(client: TestClient) -> None:
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["status"] == 404
    assert body["title"] == "Not Found"
    assert body["instance"] == "/does-not-exist"
    assert body["type"].endswith("/not-found")


def test_validation_error_returns_problem_details(
    application_info: ApplicationInfo,
) -> None:
    app = create_rest_app(application_info)

    @app.get("/_test/validation")
    def _validation_route(count: int) -> dict[str, int]:
        return {"count": count}

    with TestClient(app) as client:
        response = client.get("/_test/validation", params={"count": "not-an-int"})

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["title"] == "Request Validation Error"
    assert body["instance"] == "/_test/validation"
    assert body["errors"]
    assert body["errors"][0]["loc"] == ["query", "count"]


def test_unhandled_exception_returns_generic_problem(
    application_info: ApplicationInfo,
) -> None:
    app = create_rest_app(application_info)

    @app.get("/_test/error")
    def _error_route() -> None:
        raise RuntimeError("internal-secret-detail")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/_test/error")

    assert response.status_code == 500
    assert response.headers["content-type"].startswith("application/problem+json")
    assert "internal-secret-detail" not in response.text
    body = response.json()
    assert body["title"] == "Internal Server Error"
    assert body["detail"] == "An unexpected error occurred."
    assert body["instance"] == "/_test/error"
