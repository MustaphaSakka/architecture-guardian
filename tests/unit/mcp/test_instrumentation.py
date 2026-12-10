"""Instrumentation tests for the MCP handlers."""

from __future__ import annotations

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from architecture_guardian.application.dto import WorkspaceSource
from architecture_guardian.application.exceptions import (
    LoadErrorCode,
    RuleCatalogError,
    RuleCatalogErrorCode,
    WorkspaceAccessError,
)
from architecture_guardian.application.services import NullObservability
from architecture_guardian.domain.analysis import ArchitectureAnalysisReport
from architecture_guardian.domain.rules.report import EvaluationReport
from architecture_guardian.infrastructure.observability import LangfuseObservability
from architecture_guardian.interfaces.mcp.handlers import ArchitectureGuardianMCPHandlers
from tests.unit.analysis.helpers import evaluation_report
from tests.unit.mcp.helpers import (
    FakeAnalyzeArchitecture,
    FakeEvaluateArchitecture,
    FakeLoadArchitecture,
    analysis_report,
    create_handlers,
    loaded_architecture,
)
from tests.unit.observability.helpers import (
    FakeClient,
    RecordedObservation,
    RecordingObservability,
    metadata_of,
)


class SpanningEvaluate(FakeEvaluateArchitecture):
    def __init__(
        self,
        observability: RecordingObservability,
        *,
        result: EvaluationReport | None = None,
        error: Exception | None = None,
    ) -> None:
        super().__init__(result=result, error=error)
        self._observability = observability

    async def execute(self, source: WorkspaceSource) -> EvaluationReport:
        with self._observability.observation("architecture.evaluate"):
            return await super().execute(source)


class SpanningAnalyze(FakeAnalyzeArchitecture):
    def __init__(
        self,
        observability: RecordingObservability,
        *,
        result: ArchitectureAnalysisReport | None = None,
        error: Exception | None = None,
    ) -> None:
        super().__init__(result=result, error=error)
        self._observability = observability

    async def execute(
        self,
        evaluation: EvaluationReport,
        *,
        enabled: bool | None = None,
    ) -> ArchitectureAnalysisReport:
        with self._observability.observation("analysis.qualitative"):
            return await super().execute(evaluation, enabled=enabled)


def _by_name(observability: RecordingObservability, name: str) -> RecordedObservation:
    matches = [
        observation for observation in observability.observations if observation.name == name
    ]
    assert len(matches) == 1, f"expected one {name!r} observation, got {len(matches)}"
    return matches[0]


async def test_three_tools_create_tool_spans() -> None:
    observability = RecordingObservability()
    handlers, _, _, _ = create_handlers(observability=observability)

    await handlers.load_architecture("workspace.dsl")
    await handlers.evaluate_architecture("workspace.dsl")
    await handlers.analyze_architecture("workspace.dsl", enable_ai=False)

    for name in (
        "mcp.load_architecture",
        "mcp.evaluate_architecture",
        "mcp.analyze_architecture",
    ):
        observation = _by_name(observability, name)
        assert observation.kind == "tool"
        assert observation.parent is None


async def test_load_tool_records_success_metadata() -> None:
    observability = RecordingObservability()
    handlers, _, _, _ = create_handlers(observability=observability)

    await handlers.load_architecture("workspace.dsl")

    metadata = metadata_of(_by_name(observability, "mcp.load_architecture"))
    assert metadata["status"] == "success"
    assert metadata["element_count"] == 4
    assert metadata["relationship_count"] == 2
    assert metadata["view_count"] == 1
    assert metadata["diagnostic_count"] == 1
    assert isinstance(metadata["duration_ms"], int)


async def test_evaluate_tool_records_success_metadata() -> None:
    observability = RecordingObservability()
    handlers, _, _, _ = create_handlers(observability=observability)

    await handlers.evaluate_architecture("workspace.dsl")

    metadata = metadata_of(_by_name(observability, "mcp.evaluate_architecture"))
    assert metadata["status"] == "success"
    assert metadata["global_status"] == "FAIL"
    assert metadata["quality_gate_status"] == "PASS"
    assert metadata["rules_evaluated"] == 3
    assert metadata["rules_passed"] == 1
    assert metadata["rules_failed"] == 1
    assert metadata["element_count"] == 4
    assert metadata["relationship_count"] == 2


async def test_analyze_tool_records_success_metadata() -> None:
    observability = RecordingObservability()
    handlers, _, _, _ = create_handlers(observability=observability)

    await handlers.analyze_architecture("workspace.dsl", enable_ai=False)

    metadata = metadata_of(_by_name(observability, "mcp.analyze_architecture"))
    assert metadata["status"] == "success"
    assert metadata["analysis_status"] == "COMPLETED"
    assert metadata["risk_count"] == 1
    assert metadata["recommendation_count"] == 1
    assert metadata["grounded_risk_count"] == 1
    assert metadata["grounded_recommendation_count"] == 1
    assert metadata["global_status"] == "FAIL"
    assert metadata["quality_gate_status"] == "PASS"


async def test_evaluate_tool_error_is_recorded_and_translated() -> None:
    observability = RecordingObservability()
    handlers, _, _, _ = create_handlers(
        evaluate_error=WorkspaceAccessError(
            LoadErrorCode.WORKSPACE_NOT_FOUND,
            "Workspace file was not found.",
        ),
        observability=observability,
    )

    with pytest.raises(ToolError, match="WORKSPACE_NOT_FOUND"):
        await handlers.evaluate_architecture("missing.dsl")

    observation = _by_name(observability, "mcp.evaluate_architecture")
    assert observation.errors == [("WORKSPACE_NOT_FOUND", "WorkspaceAccessError")]
    assert metadata_of(observation)["status"] == "error"


async def test_load_tool_error_is_recorded_and_translated() -> None:
    observability = RecordingObservability()
    handlers, _, _, _ = create_handlers(
        load_error=WorkspaceAccessError(
            LoadErrorCode.WORKSPACE_PATH_NOT_ALLOWED,
            "Workspace path is not allowed.",
        ),
        observability=observability,
    )

    with pytest.raises(ToolError, match="WORKSPACE_PATH_NOT_ALLOWED"):
        await handlers.load_architecture("../outside.dsl")

    observation = _by_name(observability, "mcp.load_architecture")
    assert observation.errors == [("WORKSPACE_PATH_NOT_ALLOWED", "WorkspaceAccessError")]
    assert metadata_of(observation)["status"] == "error"


async def test_analyze_tool_error_is_recorded_on_both_spans() -> None:
    observability = RecordingObservability()
    handlers, _, _, _ = create_handlers(
        analyze_error=RuleCatalogError(
            RuleCatalogErrorCode.NO_ENABLED_RULES,
            "No enabled rule.",
        ),
        observability=observability,
    )

    with pytest.raises(ToolError, match="NO_ENABLED_RULES"):
        await handlers.analyze_architecture("workspace.dsl")

    tool = _by_name(observability, "mcp.analyze_architecture")
    analysis = _by_name(observability, "architecture.analyze")
    assert tool.errors == [("NO_ENABLED_RULES", "RuleCatalogError")]
    assert analysis.errors == [("NO_ENABLED_RULES", "RuleCatalogError")]


async def test_unexpected_error_is_isolated() -> None:
    observability = RecordingObservability()
    handlers, _, _, _ = create_handlers(
        load_error=RuntimeError(r"C:\secret\architecture.dsl"),
        observability=observability,
    )

    with pytest.raises(ToolError) as error:
        await handlers.load_architecture("workspace.dsl")

    assert "Unexpected error while executing load_architecture." in str(error.value)
    assert "secret" not in str(error.value)
    observation = _by_name(observability, "mcp.load_architecture")
    assert observation.errors == [("UNEXPECTED_ERROR", "RuntimeError")]


async def test_analyze_tool_nests_m3_and_m4_under_architecture_analyze() -> None:
    observability = RecordingObservability()
    evaluate = SpanningEvaluate(observability, result=evaluation_report())
    analyze = SpanningAnalyze(observability, result=analysis_report())
    handlers = ArchitectureGuardianMCPHandlers(
        load_architecture=FakeLoadArchitecture(result=loaded_architecture()),
        evaluate_architecture=evaluate,
        analyze_architecture=analyze,
        observability=observability,
    )

    await handlers.analyze_architecture("workspace.dsl", enable_ai=False)

    assert _by_name(observability, "mcp.analyze_architecture").parent is None
    assert _by_name(observability, "architecture.analyze").parent == ("mcp.analyze_architecture")
    assert _by_name(observability, "architecture.evaluate").parent == "architecture.analyze"
    assert _by_name(observability, "analysis.qualitative").parent == "architecture.analyze"


async def test_evaluate_tool_nests_m3_under_tool_span() -> None:
    observability = RecordingObservability()
    evaluate = SpanningEvaluate(observability, result=evaluation_report())
    handlers = ArchitectureGuardianMCPHandlers(
        load_architecture=FakeLoadArchitecture(result=loaded_architecture()),
        evaluate_architecture=evaluate,
        analyze_architecture=FakeAnalyzeArchitecture(result=analysis_report()),
        observability=observability,
    )

    await handlers.evaluate_architecture("workspace.dsl")

    assert _by_name(observability, "mcp.evaluate_architecture").parent is None
    assert _by_name(observability, "architecture.evaluate").parent == ("mcp.evaluate_architecture")


async def test_trace_attributes_are_propagated_per_tool() -> None:
    observability = RecordingObservability()
    handlers, _, _, _ = create_handlers(observability=observability)

    await handlers.load_architecture("workspace.dsl")
    await handlers.evaluate_architecture("workspace.dsl")
    await handlers.analyze_architecture("workspace.dsl", enable_ai=False)

    assert observability.attribute_calls == [
        {
            "trace_name": "architecture.load",
            "metadata": {"interface": "mcp", "tool": "load_architecture"},
            "tags": ["mcp", "m2"],
        },
        {
            "trace_name": "architecture.evaluate",
            "metadata": {"interface": "mcp", "tool": "evaluate_architecture"},
            "tags": ["mcp", "m3"],
        },
        {
            "trace_name": "architecture.analyze",
            "metadata": {"interface": "mcp", "tool": "analyze_architecture"},
            "tags": ["mcp", "m3", "m4"],
        },
    ]


async def test_tool_arguments_and_content_are_not_recorded() -> None:
    observability = RecordingObservability()
    handlers, _, _, _ = create_handlers(observability=observability)

    await handlers.analyze_architecture("secret/workspace.dsl", enable_ai=False)

    serialized = repr(
        [
            (observation.name, observation.input, observation.metadata, observation.updates)
            for observation in observability.observations
        ]
    )
    for forbidden in (
        "secret/workspace.dsl",
        "Workspace de test",
        "Synthese M4.",
        "Description du risque",
        "Regle SEC-001",
    ):
        assert forbidden not in serialized


@pytest.mark.parametrize(
    "client",
    [
        FakeClient(fail_start=True),
        FakeClient(fail_update=True),
        FakeClient(fail_exit=True),
        FakeClient(fail_trace_id=True),
    ],
)
async def test_langfuse_adapter_failure_does_not_break_tools(client: FakeClient) -> None:
    handlers, _, _, _ = create_handlers(observability=LangfuseObservability(client))

    load_output = await handlers.load_architecture("workspace.dsl")
    evaluate_output = await handlers.evaluate_architecture("workspace.dsl")
    analyze_output = await handlers.analyze_architecture("workspace.dsl", enable_ai=False)

    assert load_output.workspace_id == "w1"
    assert evaluate_output.summary.rules_evaluated == 3
    assert analyze_output.analysis.risks[0].id == "RISK-001"


async def test_null_observability_keeps_mcp_behavior() -> None:
    handlers, _, _, _ = create_handlers(observability=NullObservability())

    load_output = await handlers.load_architecture("workspace.dsl")
    evaluate_output = await handlers.evaluate_architecture("workspace.dsl")
    analyze_output = await handlers.analyze_architecture("workspace.dsl", enable_ai=False)

    assert load_output.c4.element_count == 4
    assert evaluate_output.quality_gate.status.value == "PASS"
    assert analyze_output.analysis.status.value == "COMPLETED"
