"""Unit tests for MCP handler mapping and error translation."""

from __future__ import annotations

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from architecture_guardian.application.exceptions import (
    LoadErrorCode,
    RuleCatalogError,
    RuleCatalogErrorCode,
    WorkspaceAccessError,
)
from architecture_guardian.domain.analysis import AnalysisErrorCode, AnalysisStatus
from tests.unit.analysis.helpers import evaluation_report
from tests.unit.mcp.helpers import create_handlers, skipped_analysis_report


async def test_load_architecture_maps_summary() -> None:
    handlers, load, _, _ = create_handlers()

    output = await handlers.load_architecture("workspace.dsl")

    assert output.workspace_id == "w1"
    assert output.workspace_name == "Workspace de test"
    assert output.c4.element_count == 4
    assert output.c4.relationship_count == 2
    assert output.c4.view_count == 1
    assert output.c4.elements_by_type == {
        "CONTAINER": 2,
        "PERSON": 1,
        "SOFTWARE_SYSTEM": 1,
    }
    assert output.c4.views[0].key == "system-context"
    assert output.c4.views[0].type.value == "SYSTEM_CONTEXT"
    assert output.diagnostics[0].code.value == "MISSING_DESCRIPTION"
    assert output.structurizr_version == "2026.09.19"
    assert load.sources[0].path == "workspace.dsl"


async def test_evaluate_architecture_maps_status_gate_and_findings() -> None:
    handlers, _, _, _ = create_handlers()

    output = await handlers.evaluate_architecture("workspace.dsl")

    assert output.global_status.value == "FAIL"
    assert output.quality_gate.status.value == "PASS"
    assert output.summary.rules_evaluated == 3
    assert output.summary.failed == 1
    assert output.summary.passed == 1
    assert output.summary.inconclusive == 1
    assert output.results[0].rule_id == "SEC-001"
    assert output.results[0].severity.value == "HIGH"
    assert output.results[0].findings[0].subject_id == "api"
    assert output.results[0].recommendation == "Rule SEC-001 recommendation"
    assert output.quality_gate.blocking_severities[0].value == "CRITICAL"


async def test_analyze_architecture_maps_m3_and_m4_reports() -> None:
    handlers, _, evaluate, analyze = create_handlers()

    output = await handlers.analyze_architecture("workspace.dsl", enable_ai=False)

    assert output.m3_summary.workspace_name == "Workspace de test"
    assert output.m3_summary.quality_gate_status.value == "PASS"
    assert output.m3_summary.rules_evaluated == 3
    assert output.m3_summary.failed == 1
    assert output.analysis.status is AnalysisStatus.COMPLETED
    assert output.analysis.risks[0].id == "RISK-001"
    assert output.analysis.risks[0].grounded is True
    assert output.analysis.recommendations[0].related_risk_ids == ["RISK-001"]
    assert output.analysis.metadata.reasoning_tokens == 5
    assert output.analysis.metadata.finish_reason == "stop"
    assert output.analysis.metadata.context_characters == 1_234
    assert output.analysis.grounding_warnings[0].code == "UNKNOWN_ELEMENT"
    assert analyze.enabled is False
    assert len(evaluate.sources) == 1
    assert len(analyze.evaluations) == 1


async def test_analyze_architecture_can_return_skipped_analysis() -> None:
    handlers, _, _, _ = create_handlers(analyze_result=skipped_analysis_report())

    output = await handlers.analyze_architecture("workspace.dsl", enable_ai=False)

    assert output.analysis.status is AnalysisStatus.SKIPPED
    assert output.analysis.error_code is AnalysisErrorCode.AI_DISABLED
    assert output.analysis.risks == []


async def test_load_error_is_mapped_to_tool_error() -> None:
    handlers, _, _, _ = create_handlers(
        load_error=WorkspaceAccessError(
            LoadErrorCode.WORKSPACE_PATH_NOT_ALLOWED,
            "Workspace path must be relative to the allowed workspace root.",
        )
    )

    with pytest.raises(ToolError, match="WORKSPACE_PATH_NOT_ALLOWED"):
        await handlers.load_architecture("../outside.dsl")


async def test_rule_catalog_error_is_mapped_to_tool_error() -> None:
    handlers, _, _, _ = create_handlers(
        evaluate_error=RuleCatalogError(
            RuleCatalogErrorCode.NO_ENABLED_RULES,
            "The rule catalog contains no enabled rule.",
        )
    )

    with pytest.raises(ToolError, match="NO_ENABLED_RULES"):
        await handlers.evaluate_architecture("workspace.dsl")


async def test_analyze_propagates_evaluation_errors_as_tool_errors() -> None:
    handlers, _, _, _ = create_handlers(
        evaluate_error=WorkspaceAccessError(
            LoadErrorCode.WORKSPACE_NOT_FOUND,
            "Workspace file was not found.",
        )
    )

    with pytest.raises(ToolError, match="WORKSPACE_NOT_FOUND"):
        await handlers.analyze_architecture("missing.dsl")


async def test_unexpected_error_does_not_leak_details() -> None:
    handlers, _, _, _ = create_handlers(
        load_error=RuntimeError(r"C:\secret\architecture.dsl"),
    )

    with pytest.raises(ToolError) as error:
        await handlers.load_architecture("workspace.dsl")

    assert "Unexpected error while executing load_architecture." in str(error.value)
    assert "secret" not in str(error.value)
    assert "C:\\" not in str(error.value)


async def test_analyze_architecture_forwards_default_enable_ai() -> None:
    handlers, _, _, analyze = create_handlers()

    await handlers.analyze_architecture("workspace.dsl")

    assert analyze.enabled is None


def test_helpers_expose_expected_evaluation() -> None:
    report = evaluation_report()
    assert report.summary.rules_evaluated == 3
