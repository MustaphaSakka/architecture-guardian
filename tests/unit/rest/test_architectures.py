"""REST interface tests for the M6 architecture routes."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from architecture_guardian.application.dto import ApplicationInfo, WorkspaceSource
from architecture_guardian.application.exceptions import (
    LoadErrorCode,
    RuleCatalogError,
    RuleCatalogErrorCode,
    StructurizrValidationError,
    WorkspaceAccessError,
)
from architecture_guardian.application.reporting import (
    ReportBuilder,
    ReportFormat,
    ReportService,
)
from architecture_guardian.domain.analysis import AnalysisStatus
from architecture_guardian.domain.rules.enums import GateStatus
from architecture_guardian.infrastructure.reporting import (
    JsonReportRenderer,
    MarkdownReportRenderer,
)
from architecture_guardian.interfaces.rest import create_rest_app
from architecture_guardian.interfaces.rest.dependencies import RestServices
from architecture_guardian.interfaces.rest.schemas.report import ReportResponse
from tests.unit.analysis.helpers import evaluation_report
from tests.unit.mcp.helpers import (
    FakeAnalyzeArchitecture,
    FakeEvaluateArchitecture,
    FakeLoadArchitecture,
    analysis_report,
    loaded_architecture,
    skipped_analysis_report,
)

_BASE = "/api/v1/architectures"


def _fixed_clock() -> datetime:
    return datetime(2026, 12, 2, 12, 0, tzinfo=UTC)


def _report_service(application_info: ApplicationInfo) -> ReportService:
    return ReportService(
        ReportBuilder(application_info, clock=_fixed_clock),
        {
            ReportFormat.JSON: JsonReportRenderer(),
            ReportFormat.MARKDOWN: MarkdownReportRenderer(),
        },
    )


def _client(
    application_info: ApplicationInfo,
    *,
    load: FakeLoadArchitecture | None = None,
    evaluate: FakeEvaluateArchitecture | None = None,
    analyze: FakeAnalyzeArchitecture | None = None,
    max_body_bytes: int = 16_384,
) -> tuple[TestClient, FakeLoadArchitecture, FakeEvaluateArchitecture, FakeAnalyzeArchitecture]:
    load_service = load or FakeLoadArchitecture(result=loaded_architecture())
    evaluate_service = evaluate or FakeEvaluateArchitecture(result=evaluation_report())
    analyze_service = analyze or FakeAnalyzeArchitecture(result=analysis_report())
    services = RestServices(
        load_architecture=load_service,
        evaluate_architecture=evaluate_service,
        analyze_architecture=analyze_service,
        report_service=_report_service(application_info),
    )
    app = create_rest_app(
        application_info,
        services=services,
        max_request_body_bytes=max_body_bytes,
    )
    return (
        TestClient(app, raise_server_exceptions=False),
        load_service,
        evaluate_service,
        analyze_service,
    )


def test_load_returns_the_report_contract(application_info: ApplicationInfo) -> None:
    client, _load, _evaluate, _analyze = _client(application_info)

    response = client.post(f"{_BASE}/load", json={"workspace_path": "workspace.dsl"})

    assert response.status_code == 200
    payload = ReportResponse.model_validate(response.json())
    assert payload.schema_version == "1.1"
    assert payload.analysis_type == "load"
    assert payload.architecture.source_path == "workspace.dsl"
    assert payload.architecture.counts.elements == 4
    assert payload.architecture.counts.relationships == 2
    assert [element.id for element in payload.architecture.elements] == [
        "api",
        "db",
        "sys",
        "user",
    ]
    assert [relationship.id for relationship in payload.architecture.relationships] == [
        "rel-api-db",
        "rel-user-api",
    ]
    assert payload.deterministic_validation is None
    assert payload.ai_analysis is None


def test_evaluate_gate_fail_is_a_successful_http_response(
    application_info: ApplicationInfo,
) -> None:
    client, _load, _evaluate, _analyze = _client(
        application_info,
        evaluate=FakeEvaluateArchitecture(result=evaluation_report(gate_status=GateStatus.FAIL)),
    )

    response = client.post(
        f"{_BASE}/evaluate",
        json={"workspace_path": "workspace.dsl"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["deterministic_validation"]["quality_gate"]["status"] == "FAIL"
    assert payload["ai_analysis"] is None


def test_analyze_no_ai_uses_the_same_m3_report_once(
    application_info: ApplicationInfo,
) -> None:
    evaluation = evaluation_report()
    evaluate = FakeEvaluateArchitecture(result=evaluation)
    analyze = FakeAnalyzeArchitecture(result=skipped_analysis_report())
    client, _load, _evaluate, _analyze = _client(
        application_info,
        evaluate=evaluate,
        analyze=analyze,
    )

    response = client.post(
        f"{_BASE}/analyze",
        json={"workspace_path": "workspace.dsl", "enable_ai": False},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["ai_analysis"]["status"] == AnalysisStatus.SKIPPED.value
    assert payload["ai_analysis"]["error_code"] == "AI_DISABLED"
    assert payload["deterministic_validation"] is not None
    assert len(evaluate.sources) == 1
    assert analyze.enabled is False
    assert analyze.evaluations == [evaluation]


def test_analyze_without_override_uses_global_configuration(
    application_info: ApplicationInfo,
) -> None:
    client, _load, _evaluate, analyze = _client(application_info)

    response = client.post(
        f"{_BASE}/analyze",
        json={"workspace_path": "workspace.dsl"},
    )

    assert response.status_code == 200
    assert analyze.enabled is None


def test_workspace_not_found_returns_problem_details(
    application_info: ApplicationInfo,
) -> None:
    client, _load, _evaluate, _analyze = _client(
        application_info,
        load=FakeLoadArchitecture(
            error=WorkspaceAccessError(
                LoadErrorCode.WORKSPACE_NOT_FOUND,
                "Workspace file was not found.",
            )
        ),
    )

    response = client.post(f"{_BASE}/load", json={"workspace_path": "missing.dsl"})

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["code"] == "WORKSPACE_NOT_FOUND"
    assert body["detail"] == "Workspace file was not found."


def test_path_not_allowed_returns_403(application_info: ApplicationInfo) -> None:
    client, _load, _evaluate, _analyze = _client(
        application_info,
        load=FakeLoadArchitecture(
            error=WorkspaceAccessError(
                LoadErrorCode.WORKSPACE_PATH_NOT_ALLOWED,
                "Workspace path is outside the allowed workspace root.",
            )
        ),
    )

    response = client.post(f"{_BASE}/load", json={"workspace_path": "../secret.dsl"})

    assert response.status_code == 403
    assert response.json()["code"] == "WORKSPACE_PATH_NOT_ALLOWED"


def test_invalid_dsl_returns_422(application_info: ApplicationInfo) -> None:
    client, _load, _evaluate, _analyze = _client(
        application_info,
        load=FakeLoadArchitecture(
            error=StructurizrValidationError(
                LoadErrorCode.DSL_VALIDATION_FAILED,
                "Structurizr command failed.",
            )
        ),
    )

    response = client.post(f"{_BASE}/load", json={"workspace_path": "invalid.dsl"})

    assert response.status_code == 422
    assert response.json()["code"] == "DSL_VALIDATION_FAILED"


def test_rule_catalog_error_returns_500_without_internal_detail(
    application_info: ApplicationInfo,
) -> None:
    client, _load, _evaluate, _analyze = _client(
        application_info,
        evaluate=FakeEvaluateArchitecture(
            error=RuleCatalogError(
                RuleCatalogErrorCode.RULE_CATALOG_INVALID,
                "The rule catalog could not be loaded from /secret/rules.",
            )
        ),
    )

    response = client.post(f"{_BASE}/evaluate", json={"workspace_path": "workspace.dsl"})

    assert response.status_code == 500
    assert response.json()["code"] == "RULE_CATALOG_INVALID"
    assert "/secret/rules" not in response.text


def test_unexpected_error_returns_a_generic_500(application_info: ApplicationInfo) -> None:
    client, _load, _evaluate, _analyze = _client(
        application_info,
        load=FakeLoadArchitecture(error=RuntimeError("internal-secret-detail")),
    )

    response = client.post(f"{_BASE}/load", json={"workspace_path": "workspace.dsl"})

    assert response.status_code == 500
    assert response.json()["code"] == "INTERNAL_ERROR"
    assert "internal-secret-detail" not in response.text


def test_request_validation_returns_problem_details(
    application_info: ApplicationInfo,
) -> None:
    client, _load, _evaluate, _analyze = _client(application_info)

    response = client.post(
        f"{_BASE}/load",
        json={"workspace_path": "workspace.dsl", "unexpected": True},
    )

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "REQUEST_VALIDATION_FAILED"
    assert body["errors"]


def test_oversized_body_is_rejected_before_the_route(
    application_info: ApplicationInfo,
) -> None:
    client, _load, _evaluate, _analyze = _client(
        application_info,
        max_body_bytes=128,
    )

    response = client.post(
        f"{_BASE}/load",
        json={"workspace_path": "x" * 1_000},
    )

    assert response.status_code == 413
    assert response.json()["code"] == "REQUEST_TOO_LARGE"


def test_markdown_format_returns_markdown(application_info: ApplicationInfo) -> None:
    client, _load, _evaluate, _analyze = _client(application_info)

    response = client.post(
        f"{_BASE}/evaluate?format=markdown",
        json={"workspace_path": "workspace.dsl"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert "# Architecture Guardian" in response.text
    assert "## Validation déterministe (M3)" in response.text


def test_openapi_documents_all_m6_endpoints(application_info: ApplicationInfo) -> None:
    client, _load, _evaluate, _analyze = _client(application_info)

    response = client.get("/openapi.json")

    assert response.status_code == 200
    body = response.json()
    paths = body["paths"]
    schemas = body["components"]["schemas"]
    assert f"{_BASE}/load" in paths
    assert f"{_BASE}/evaluate" in paths
    assert f"{_BASE}/analyze" in paths
    assert "ReportResponse" in schemas
    assert "ElementReport" in schemas
    assert "RelationshipReport" in schemas
    assert set(schemas["ElementReport"]["properties"]) == {
        "id",
        "architecture_id",
        "type",
        "name",
        "description",
        "technology",
        "parent_id",
    }
    assert set(schemas["RelationshipReport"]["properties"]) == {
        "id",
        "architecture_id",
        "source_id",
        "destination_id",
        "description",
        "technology",
    }
    architecture_properties = schemas["ArchitectureReport"]["properties"]
    assert "elements" in architecture_properties
    assert "relationships" in architecture_properties
    version_schema = schemas["ReportResponse"]["properties"]["schema_version"]
    assert version_schema.get("const") == "1.1" or version_schema.get("enum") == ["1.1"]


def test_error_payloads_never_contain_absolute_paths(
    application_info: ApplicationInfo,
) -> None:
    client, _load, _evaluate, _analyze = _client(
        application_info,
        load=FakeLoadArchitecture(
            error=WorkspaceAccessError(
                LoadErrorCode.WORKSPACE_NOT_FOUND,
                "Workspace file was not found.",
            )
        ),
    )

    response = client.post(f"{_BASE}/load", json={"workspace_path": "missing.dsl"})

    assert "C:\\" not in response.text


@pytest.mark.parametrize("path", ["examples/../workspace.dsl", "C:\\workspace.dsl"])
def test_workspace_path_is_delegated_unchanged_to_the_loader(
    application_info: ApplicationInfo,
    path: str,
) -> None:
    client, load, _evaluate, _analyze = _client(application_info)

    response = client.post(f"{_BASE}/load", json={"workspace_path": path})

    assert response.status_code == 200
    assert load.sources == [WorkspaceSource(path=path)]
