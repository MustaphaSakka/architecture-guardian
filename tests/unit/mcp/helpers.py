"""Fixtures and fakes for MCP interface tests."""

from __future__ import annotations

from typing import Any

from mcp.server import MCPServer

from architecture_guardian.application.dto import (
    ApplicationInfo,
    LoadedArchitecture,
    WorkspaceSource,
)
from architecture_guardian.application.ports import Observability
from architecture_guardian.application.use_cases import (
    AnalyzeArchitecture,
    EvaluateArchitecture,
    LoadArchitecture,
)
from architecture_guardian.domain.analysis import (
    AnalysisErrorCode,
    AnalysisHypothesis,
    AnalysisMetadata,
    AnalysisObservation,
    AnalysisSource,
    AnalysisStatus,
    ArchitectureAnalysisReport,
    ArchitectureRecommendation,
    ArchitectureRisk,
    EvidenceReference,
    GroundingWarning,
    MissingInformation,
    OverallAssessment,
    RiskSeverity,
)
from architecture_guardian.domain.diagnostics import (
    Diagnostic,
    DiagnosticCode,
    DiagnosticSeverity,
)
from architecture_guardian.domain.model import (
    ArchitectureModel,
    View,
    ViewType,
    Workspace,
)
from architecture_guardian.domain.rules.report import EvaluationReport
from architecture_guardian.interfaces.mcp.handlers import ArchitectureGuardianMCPHandlers
from architecture_guardian.interfaces.mcp.server import create_mcp_server
from tests.unit.analysis.helpers import analysis_model, evaluation_report


def loaded_architecture() -> LoadedArchitecture:
    base = analysis_model()
    view = View(
        key="system-context",
        name="System Context",
        type=ViewType.SYSTEM_CONTEXT,
        element_ids=("user", "sys"),
    )
    model = ArchitectureModel(
        elements=base.elements,
        relationships=base.relationships,
        views=(view,),
    )
    return LoadedArchitecture(
        source=WorkspaceSource(path="workspace.dsl"),
        workspace=Workspace(
            id="w1",
            name="Workspace de test",
            description="Workspace de demonstration",
            model=model,
        ),
        diagnostics=(
            Diagnostic(
                code=DiagnosticCode.MISSING_DESCRIPTION,
                severity=DiagnosticSeverity.WARNING,
                message="Element has no description.",
                path="$.model.people[0]",
            ),
        ),
        structurizr_version="2026.09.19",
    )


def analysis_report() -> ArchitectureAnalysisReport:
    evidence = EvidenceReference(
        source=AnalysisSource.M3_RULE_RESULT,
        description="Regle SEC-001 en echec.",
        rule_id="SEC-001",
    )
    return ArchitectureAnalysisReport(
        status=AnalysisStatus.COMPLETED,
        summary="Synthese M4.",
        overall_assessment=OverallAssessment.CONCERNS,
        metadata=AnalysisMetadata(
            provider="mock",
            model="mock",
            prompt_version="mock-v1",
            response_format="none",
            duration_ms=42,
            input_tokens=10,
            output_tokens=20,
            total_tokens=30,
            reasoning_tokens=5,
            finish_reason="stop",
            content_characters=120,
            reasoning_characters=40,
            max_output_tokens=16_000,
            context_characters=1_234,
        ),
        risks=(
            ArchitectureRisk(
                id="RISK-001",
                title="Risque M3",
                description="Description du risque.",
                severity=RiskSeverity.HIGH,
                confidence=0.8,
                recommendation="Corriger le risque.",
                affected_element_ids=("api",),
                affected_relationship_ids=("rel-api-db",),
                related_rule_ids=("SEC-001",),
                evidence=(evidence,),
                grounded=True,
            ),
        ),
        recommendations=(
            ArchitectureRecommendation(
                id="REC-001",
                title="Recommandation",
                description="Description de la recommandation.",
                priority=RiskSeverity.HIGH,
                related_risk_ids=("RISK-001",),
                related_rule_ids=("SEC-001",),
                affected_element_ids=("api",),
                evidence=(evidence,),
                grounded=True,
            ),
        ),
        observations=(
            AnalysisObservation(
                id="OBS-001",
                text="Constat M3.",
                source=AnalysisSource.M3_RULE_RESULT,
                rule_ids=("SEC-001",),
                grounded=True,
            ),
        ),
        hypotheses=(
            AnalysisHypothesis(
                id="HYP-001",
                text="Hypothese.",
                rationale="Justification.",
                rule_ids=("SEC-001",),
                grounded=True,
            ),
        ),
        missing_information=(
            MissingInformation(
                id="MISS-001",
                description="Information absente.",
                impact="Impact sur l'analyse.",
                rule_ids=("SEC-001",),
            ),
        ),
        grounding_warnings=(
            GroundingWarning(
                code="UNKNOWN_ELEMENT",
                message="Unknown element removed.",
                reference="ghost",
            ),
        ),
        context_warnings=("Context reduced.",),
    )


def skipped_analysis_report() -> ArchitectureAnalysisReport:
    return ArchitectureAnalysisReport(
        status=AnalysisStatus.SKIPPED,
        summary="L'analyse IA est desactivee.",
        metadata=AnalysisMetadata(
            provider="disabled",
            model="none",
            prompt_version="none",
            response_format="none",
        ),
        error_code=AnalysisErrorCode.AI_DISABLED,
        error_message="L'analyse IA est desactivee.",
    )


class FakeLoadArchitecture(LoadArchitecture):
    def __init__(
        self,
        *,
        result: LoadedArchitecture | None = None,
        error: Exception | None = None,
    ) -> None:
        self.result = result
        self.error = error
        self.sources: list[WorkspaceSource] = []

    async def execute(self, source: WorkspaceSource) -> LoadedArchitecture:
        self.sources.append(source)
        if self.error is not None:
            raise self.error
        if self.result is None:
            raise AssertionError("No load result configured")
        return self.result


class FakeEvaluateArchitecture(EvaluateArchitecture):
    def __init__(
        self,
        *,
        result: EvaluationReport | None = None,
        error: Exception | None = None,
    ) -> None:
        self.result = result
        self.error = error
        self.sources: list[WorkspaceSource] = []

    async def execute(self, source: WorkspaceSource) -> EvaluationReport:
        self.sources.append(source)
        if self.error is not None:
            raise self.error
        if self.result is None:
            raise AssertionError("No evaluation result configured")
        return self.result


class FakeAnalyzeArchitecture(AnalyzeArchitecture):
    def __init__(
        self,
        *,
        result: ArchitectureAnalysisReport | None = None,
        error: Exception | None = None,
    ) -> None:
        self.result = result
        self.error = error
        self.evaluations: list[EvaluationReport] = []
        self.enabled: bool | None = None

    async def execute(
        self,
        evaluation: EvaluationReport,
        *,
        enabled: bool | None = None,
    ) -> ArchitectureAnalysisReport:
        self.evaluations.append(evaluation)
        self.enabled = enabled
        if self.error is not None:
            raise self.error
        if self.result is None:
            raise AssertionError("No analysis result configured")
        return self.result


def create_handlers(
    *,
    load_result: LoadedArchitecture | None = None,
    load_error: Exception | None = None,
    evaluate_result: EvaluationReport | None = None,
    evaluate_error: Exception | None = None,
    analyze_result: ArchitectureAnalysisReport | None = None,
    analyze_error: Exception | None = None,
    observability: Observability | None = None,
) -> tuple[
    ArchitectureGuardianMCPHandlers,
    FakeLoadArchitecture,
    FakeEvaluateArchitecture,
    FakeAnalyzeArchitecture,
]:
    load = FakeLoadArchitecture(
        result=load_result or loaded_architecture(),
        error=load_error,
    )
    evaluate = FakeEvaluateArchitecture(
        result=evaluate_result or evaluation_report(),
        error=evaluate_error,
    )
    analyze = FakeAnalyzeArchitecture(
        result=analyze_result or analysis_report(),
        error=analyze_error,
    )
    handlers = ArchitectureGuardianMCPHandlers(
        load_architecture=load,
        evaluate_architecture=evaluate,
        analyze_architecture=analyze,
        observability=observability,
    )
    return handlers, load, evaluate, analyze


def create_test_server(
    *,
    load_result: LoadedArchitecture | None = None,
    evaluate_result: EvaluationReport | None = None,
    analyze_result: ArchitectureAnalysisReport | None = None,
) -> MCPServer[Any]:
    _handlers, load, evaluate, analyze = create_handlers(
        load_result=load_result,
        evaluate_result=evaluate_result,
        analyze_result=analyze_result,
    )
    server = create_mcp_server(
        ApplicationInfo(
            name="architecture-guardian",
            version="0.1.0",
            environment="test",
        ),
        load,
        evaluate,
        analyze,
    )
    return server
