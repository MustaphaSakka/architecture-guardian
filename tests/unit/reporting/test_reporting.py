"""Unit and contract tests for the reporting layer."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime

import pytest

from architecture_guardian.application.dto import ApplicationInfo
from architecture_guardian.application.reporting import (
    ReportBuilder,
    ReportDocument,
    ReportFormat,
    ReportKind,
    ReportService,
    UnsupportedReportFormatError,
)
from architecture_guardian.domain.exceptions import DomainValidationError
from architecture_guardian.domain.rules.enums import GateStatus
from architecture_guardian.domain.rules.results import RuleResult
from architecture_guardian.infrastructure.reporting import (
    JsonReportRenderer,
    MarkdownReportRenderer,
    report_payload,
)
from architecture_guardian.interfaces.rest.schemas.report import ReportResponse
from tests.unit.analysis.helpers import evaluation_report, rule_result
from tests.unit.mcp.helpers import (
    analysis_report,
    loaded_architecture,
    skipped_analysis_report,
)


def _application_info() -> ApplicationInfo:
    return ApplicationInfo(
        name="architecture-guardian",
        version="0.1.0",
        environment="test",
    )


def _fixed_clock() -> datetime:
    return datetime(2026, 12, 2, 12, 0, tzinfo=UTC)


def _builder() -> ReportBuilder:
    return ReportBuilder(_application_info(), clock=_fixed_clock)


def _service() -> ReportService:
    return ReportService(
        _builder(),
        {
            ReportFormat.JSON: JsonReportRenderer(),
            ReportFormat.MARKDOWN: MarkdownReportRenderer(),
        },
    )


def test_load_report_exposes_architecture_without_m3_or_m4() -> None:
    payload = report_payload(_builder().for_load(loaded_architecture()))

    assert payload["schema_version"] == "1.1"
    assert payload["generated_at"] == "2026-12-02T12:00:00Z"
    assert payload["analysis_type"] == "load"
    assert payload["architecture"]["source_path"] == "workspace.dsl"
    assert payload["architecture"]["counts"]["elements"] == 4
    assert payload["architecture"]["counts"]["relationships"] == 2
    assert payload["deterministic_validation"] is None
    assert payload["ai_analysis"] is None
    assert "C:\\" not in json.dumps(payload)


def test_load_report_exposes_sorted_elements_and_relationships() -> None:
    payload = report_payload(_builder().for_load(loaded_architecture()))
    architecture = payload["architecture"]

    assert architecture["counts"] == {
        "elements": 4,
        "relationships": 2,
        "views": 1,
    }
    assert [element["id"] for element in architecture["elements"]] == [
        "api",
        "db",
        "sys",
        "user",
    ]
    assert [relationship["id"] for relationship in architecture["relationships"]] == [
        "rel-api-db",
        "rel-user-api",
    ]

    api = next(element for element in architecture["elements"] if element["id"] == "api")
    assert api == {
        "id": "api",
        "architecture_id": None,
        "type": "CONTAINER",
        "name": "API",
        "description": "Element description",
        "technology": "Python",
        "parent_id": "sys",
    }

    user = next(element for element in architecture["elements"] if element["id"] == "user")
    assert user["parent_id"] is None
    assert user["architecture_id"] is None

    relation = architecture["relationships"][0]
    assert relation == {
        "id": "rel-api-db",
        "architecture_id": None,
        "source_id": "api",
        "destination_id": "db",
        "description": "Lit et ecrit",
        "technology": "JDBC",
    }

    element_ids = {element["id"] for element in architecture["elements"]}
    assert all(
        relationship["source_id"] in element_ids for relationship in architecture["relationships"]
    )
    assert all(
        relationship["destination_id"] in element_ids
        for relationship in architecture["relationships"]
    )


def test_optional_architecture_ids_are_preserved_when_present() -> None:
    loaded = loaded_architecture()
    model = loaded.workspace.model
    elements = tuple(
        replace(element, architecture_id="stable-api") if element.id == "api" else element
        for element in model.elements
    )
    relationships = tuple(
        replace(relationship, architecture_id="stable-relation")
        if relationship.id == "rel-api-db"
        else relationship
        for relationship in model.relationships
    )
    loaded = replace(
        loaded,
        workspace=replace(
            loaded.workspace,
            model=replace(model, elements=elements, relationships=relationships),
        ),
    )

    payload = report_payload(_builder().for_load(loaded))
    api = next(element for element in payload["architecture"]["elements"] if element["id"] == "api")
    relation = next(
        relationship
        for relationship in payload["architecture"]["relationships"]
        if relationship["id"] == "rel-api-db"
    )

    assert api["architecture_id"] == "stable-api"
    assert relation["architecture_id"] == "stable-relation"


def test_evaluation_report_exposes_only_m3() -> None:
    evaluation = evaluation_report(gate_status=GateStatus.FAIL)
    payload = report_payload(_builder().for_evaluation(evaluation, source_path="workspace.dsl"))

    assert payload["analysis_type"] == "evaluate"
    assert payload["deterministic_validation"]["global_status"] == "FAIL"
    assert payload["deterministic_validation"]["quality_gate"]["status"] == "FAIL"
    assert payload["deterministic_validation"]["summary"]["rules_evaluated"] == 3
    assert payload["ai_analysis"] is None


def test_analysis_report_keeps_m3_and_m4_separate() -> None:
    evaluation = evaluation_report(gate_status=GateStatus.FAIL)
    payload = report_payload(
        _builder().for_analysis(
            evaluation,
            analysis_report(),
            source_path="workspace.dsl",
        )
    )

    assert payload["analysis_type"] == "analyze"
    assert payload["deterministic_validation"]["quality_gate"]["status"] == "FAIL"
    assert payload["ai_analysis"]["status"] == "COMPLETED"
    assert payload["ai_analysis"]["overall_assessment"] == "CONCERNS"
    assert payload["ai_analysis"]["risks"][0]["id"] == "RISK-001"
    assert payload["deterministic_validation"]["results"][0]["rule_id"] == "SEC-001"


def test_skipped_analysis_is_reported_without_inventing_risks() -> None:
    payload = report_payload(
        _builder().for_analysis(
            evaluation_report(),
            skipped_analysis_report(),
            source_path="workspace.dsl",
        )
    )

    analysis = payload["ai_analysis"]
    assert analysis["status"] == "SKIPPED"
    assert analysis["error_code"] == "AI_DISABLED"
    assert analysis["risks"] == []
    assert analysis["recommendations"] == []
    assert payload["deterministic_validation"] is not None


@pytest.mark.parametrize("kind", [ReportKind.LOAD, ReportKind.EVALUATE, ReportKind.ANALYZE])
def test_report_payload_matches_rest_contract(kind: ReportKind) -> None:
    builder = _builder()
    if kind is ReportKind.LOAD:
        document = builder.for_load(loaded_architecture())
    elif kind is ReportKind.EVALUATE:
        document = builder.for_evaluation(evaluation_report(), source_path="workspace.dsl")
    else:
        document = builder.for_analysis(
            evaluation_report(),
            analysis_report(),
            source_path="workspace.dsl",
        )

    validated = ReportResponse.model_validate(report_payload(document))
    assert validated.schema_version == "1.1"
    assert validated.analysis_type == kind.value


def test_json_renderer_is_utf8_and_ends_with_newline() -> None:
    text = _service().render_load(loaded_architecture(), report_format=ReportFormat.JSON)

    assert text.endswith("\n")
    payload = json.loads(text)
    assert payload["analysis_type"] == "load"


def test_markdown_renderer_contains_both_sections_and_escapes_untrusted_text() -> None:
    base = rule_result("SEC-001")
    malicious = RuleResult(
        rule_id="SEC-001",
        rule_name="Rule <script>",
        rule_version="1.0.0",
        status=base.status,
        severity=base.severity,
        message="<script>alert(1)</script> | pipe",
        description="Description",
        recommendation="Recommendation",
    )
    evaluation = evaluation_report(results=(malicious,))
    text = _service().render_analysis(
        evaluation,
        analysis_report(),
        source_path="workspace.dsl",
        report_format=ReportFormat.MARKDOWN,
    )

    assert "# Architecture Guardian" in text
    assert "## Validation déterministe (M3)" in text
    assert "## Analyse qualitative (M4) — consultative" in text
    assert "&lt;script&gt;" in text
    assert "<script>" not in text
    assert "\\|" in text
    assert "Cette section ne remplace pas les résultats M3" in text


def test_report_document_rejects_incomplete_combinations() -> None:
    with pytest.raises(DomainValidationError):
        ReportDocument(
            kind=ReportKind.LOAD,
            application=_application_info(),
            generated_at=_fixed_clock(),
            source_path="workspace.dsl",
        )


def test_report_service_rejects_missing_renderer() -> None:
    service = ReportService(_builder(), {})

    with pytest.raises(UnsupportedReportFormatError):
        service.render_load(loaded_architecture(), report_format=ReportFormat.JSON)


def test_markdown_renderer_does_not_duplicate_m3_results_in_m4() -> None:
    text = _service().render_evaluation(
        evaluation_report(),
        source_path="workspace.dsl",
        report_format=ReportFormat.MARKDOWN,
    )

    assert "## Analyse qualitative (M4)" not in text
    assert "RISK-001" not in text


def test_m4_does_not_change_m3_payload_fields() -> None:
    evaluation = evaluation_report(gate_status=GateStatus.PASS)
    before = report_payload(_builder().for_evaluation(evaluation, source_path="workspace.dsl"))
    after = report_payload(
        _builder().for_analysis(
            evaluation,
            analysis_report(),
            source_path="workspace.dsl",
        )
    )

    assert before["deterministic_validation"] == after["deterministic_validation"]
