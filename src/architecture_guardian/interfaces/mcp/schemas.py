"""Pydantic schemas and domain-to-MCP mappings for the MCP interface."""

from __future__ import annotations

from collections import Counter
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from architecture_guardian.application.dto import LoadedArchitecture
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
from architecture_guardian.domain.model import View, ViewType
from architecture_guardian.domain.rules.enums import (
    EvaluationStatus,
    FindingSubject,
    GateStatus,
    GlobalStatus,
    Severity,
)
from architecture_guardian.domain.rules.quality_gate import QualityGateResult
from architecture_guardian.domain.rules.report import EvaluationReport, EvaluationSummary
from architecture_guardian.domain.rules.results import Finding, RuleResult

WorkspacePath = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=500),
]


class _OutputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class DiagnosticOutput(_OutputModel):
    code: DiagnosticCode
    severity: DiagnosticSeverity
    message: str
    path: str

    @classmethod
    def from_domain(cls, diagnostic: Diagnostic) -> DiagnosticOutput:
        return cls(
            code=diagnostic.code,
            severity=diagnostic.severity,
            message=diagnostic.message,
            path=diagnostic.path,
        )


class ViewSummary(_OutputModel):
    key: str
    name: str
    type: ViewType
    environment: str | None = None

    @classmethod
    def from_domain(cls, view: View) -> ViewSummary:
        return cls(
            key=view.key,
            name=view.name,
            type=view.type,
            environment=view.environment,
        )


class C4Summary(_OutputModel):
    element_count: int
    relationship_count: int
    view_count: int
    elements_by_type: dict[str, int]
    views: list[ViewSummary]


class LoadArchitectureOutput(_OutputModel):
    workspace_id: str | None
    workspace_name: str
    c4: C4Summary
    diagnostics: list[DiagnosticOutput]
    structurizr_version: str | None

    @classmethod
    def from_loaded(cls, loaded: LoadedArchitecture) -> LoadArchitectureOutput:
        workspace = loaded.workspace
        model = workspace.model
        elements_by_type = Counter(element.type.value for element in model.elements)
        return cls(
            workspace_id=workspace.id,
            workspace_name=workspace.name,
            c4=C4Summary(
                element_count=len(model.elements),
                relationship_count=len(model.relationships),
                view_count=len(model.views),
                elements_by_type=dict(sorted(elements_by_type.items())),
                views=[
                    ViewSummary.from_domain(view)
                    for view in sorted(model.views, key=lambda item: item.key)
                ],
            ),
            diagnostics=[
                DiagnosticOutput.from_domain(diagnostic) for diagnostic in loaded.diagnostics
            ],
            structurizr_version=loaded.structurizr_version,
        )


class FindingOutput(_OutputModel):
    subject: FindingSubject
    subject_id: str | None
    message: str
    context: dict[str, str]

    @classmethod
    def from_domain(cls, finding: Finding) -> FindingOutput:
        return cls(
            subject=finding.subject,
            subject_id=finding.subject_id,
            message=finding.message,
            context=dict(finding.context),
        )


class RuleResultOutput(_OutputModel):
    rule_id: str
    rule_name: str
    rule_version: str
    status: EvaluationStatus
    severity: Severity
    message: str
    description: str
    recommendation: str
    element_ids: list[str]
    relationship_ids: list[str]
    context: dict[str, str]
    findings: list[FindingOutput]

    @classmethod
    def from_domain(cls, result: RuleResult) -> RuleResultOutput:
        return cls(
            rule_id=result.rule_id,
            rule_name=result.rule_name,
            rule_version=result.rule_version,
            status=result.status,
            severity=result.severity,
            message=result.message,
            description=result.description,
            recommendation=result.recommendation,
            element_ids=list(result.element_ids),
            relationship_ids=list(result.relationship_ids),
            context=dict(result.context),
            findings=[FindingOutput.from_domain(finding) for finding in result.findings],
        )


class EvaluationSummaryOutput(_OutputModel):
    rules_evaluated: int
    passed: int
    failed: int
    inconclusive: int
    not_applicable: int
    errors: int
    violations_by_severity: dict[str, int]

    @classmethod
    def from_domain(cls, summary: EvaluationSummary) -> EvaluationSummaryOutput:
        return cls(
            rules_evaluated=summary.rules_evaluated,
            passed=summary.passed,
            failed=summary.failed,
            inconclusive=summary.inconclusive,
            not_applicable=summary.not_applicable,
            errors=summary.errors,
            violations_by_severity={
                severity.value: count for severity, count in summary.violations_by_severity.items()
            },
        )


class QualityGateOutput(_OutputModel):
    status: GateStatus
    blocking_severities: list[Severity]
    blocking_rule_ids: list[str]
    fail_on_inconclusive: bool
    reason: str

    @classmethod
    def from_domain(cls, quality_gate: QualityGateResult) -> QualityGateOutput:
        return cls(
            status=quality_gate.status,
            blocking_severities=sorted(
                quality_gate.blocking_severities,
                key=lambda severity: severity.rank,
            ),
            blocking_rule_ids=list(quality_gate.blocking_rule_ids),
            fail_on_inconclusive=quality_gate.fail_on_inconclusive,
            reason=quality_gate.reason,
        )


class EvaluateArchitectureOutput(_OutputModel):
    workspace_id: str | None
    workspace_name: str
    global_status: GlobalStatus
    summary: EvaluationSummaryOutput
    quality_gate: QualityGateOutput
    results: list[RuleResultOutput]
    diagnostics: list[DiagnosticOutput]
    disabled_rule_ids: list[str]
    structurizr_version: str | None

    @classmethod
    def from_report(cls, report: EvaluationReport) -> EvaluateArchitectureOutput:
        return cls(
            workspace_id=report.workspace.id,
            workspace_name=report.workspace.name,
            global_status=report.global_status,
            summary=EvaluationSummaryOutput.from_domain(report.summary),
            quality_gate=QualityGateOutput.from_domain(report.quality_gate),
            results=[RuleResultOutput.from_domain(result) for result in report.results],
            diagnostics=[
                DiagnosticOutput.from_domain(diagnostic) for diagnostic in report.diagnostics
            ],
            disabled_rule_ids=list(report.disabled_rule_ids),
            structurizr_version=report.structurizr_version,
        )


class EvidenceOutput(_OutputModel):
    source: AnalysisSource
    description: str
    element_id: str | None
    relationship_id: str | None
    rule_id: str | None

    @classmethod
    def from_domain(cls, evidence: EvidenceReference) -> EvidenceOutput:
        return cls(
            source=evidence.source,
            description=evidence.description,
            element_id=evidence.element_id,
            relationship_id=evidence.relationship_id,
            rule_id=evidence.rule_id,
        )


class RiskOutput(_OutputModel):
    id: str
    title: str
    description: str
    severity: RiskSeverity
    confidence: float
    recommendation: str
    affected_element_ids: list[str]
    affected_relationship_ids: list[str]
    related_rule_ids: list[str]
    evidence: list[EvidenceOutput]
    grounded: bool

    @classmethod
    def from_domain(cls, risk: ArchitectureRisk) -> RiskOutput:
        return cls(
            id=risk.id,
            title=risk.title,
            description=risk.description,
            severity=risk.severity,
            confidence=risk.confidence,
            recommendation=risk.recommendation,
            affected_element_ids=list(risk.affected_element_ids),
            affected_relationship_ids=list(risk.affected_relationship_ids),
            related_rule_ids=list(risk.related_rule_ids),
            evidence=[EvidenceOutput.from_domain(item) for item in risk.evidence],
            grounded=risk.grounded,
        )


class RecommendationOutput(_OutputModel):
    id: str
    title: str
    description: str
    priority: RiskSeverity
    related_risk_ids: list[str]
    related_rule_ids: list[str]
    affected_element_ids: list[str]
    affected_relationship_ids: list[str]
    evidence: list[EvidenceOutput]
    grounded: bool

    @classmethod
    def from_domain(
        cls,
        recommendation: ArchitectureRecommendation,
    ) -> RecommendationOutput:
        return cls(
            id=recommendation.id,
            title=recommendation.title,
            description=recommendation.description,
            priority=recommendation.priority,
            related_risk_ids=list(recommendation.related_risk_ids),
            related_rule_ids=list(recommendation.related_rule_ids),
            affected_element_ids=list(recommendation.affected_element_ids),
            affected_relationship_ids=list(recommendation.affected_relationship_ids),
            evidence=[EvidenceOutput.from_domain(item) for item in recommendation.evidence],
            grounded=recommendation.grounded,
        )


class ObservationOutput(_OutputModel):
    id: str
    text: str
    source: AnalysisSource
    element_ids: list[str]
    relationship_ids: list[str]
    rule_ids: list[str]
    grounded: bool

    @classmethod
    def from_domain(cls, observation: AnalysisObservation) -> ObservationOutput:
        return cls(
            id=observation.id,
            text=observation.text,
            source=observation.source,
            element_ids=list(observation.element_ids),
            relationship_ids=list(observation.relationship_ids),
            rule_ids=list(observation.rule_ids),
            grounded=observation.grounded,
        )


class HypothesisOutput(_OutputModel):
    id: str
    text: str
    rationale: str
    element_ids: list[str]
    relationship_ids: list[str]
    rule_ids: list[str]
    grounded: bool

    @classmethod
    def from_domain(cls, hypothesis: AnalysisHypothesis) -> HypothesisOutput:
        return cls(
            id=hypothesis.id,
            text=hypothesis.text,
            rationale=hypothesis.rationale,
            element_ids=list(hypothesis.element_ids),
            relationship_ids=list(hypothesis.relationship_ids),
            rule_ids=list(hypothesis.rule_ids),
            grounded=hypothesis.grounded,
        )


class MissingInformationOutput(_OutputModel):
    id: str
    description: str
    impact: str
    element_ids: list[str]
    relationship_ids: list[str]
    rule_ids: list[str]

    @classmethod
    def from_domain(cls, item: MissingInformation) -> MissingInformationOutput:
        return cls(
            id=item.id,
            description=item.description,
            impact=item.impact,
            element_ids=list(item.element_ids),
            relationship_ids=list(item.relationship_ids),
            rule_ids=list(item.rule_ids),
        )


class GroundingWarningOutput(_OutputModel):
    code: str
    message: str
    reference: str | None

    @classmethod
    def from_domain(cls, warning: GroundingWarning) -> GroundingWarningOutput:
        return cls(
            code=warning.code,
            message=warning.message,
            reference=warning.reference,
        )


class AnalysisMetadataOutput(_OutputModel):
    provider: str
    model: str
    prompt_version: str
    response_format: str
    duration_ms: int
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    reasoning_tokens: int | None
    finish_reason: str | None
    content_characters: int | None
    reasoning_characters: int | None
    max_output_tokens: int | None
    context_characters: int
    context_truncated: bool
    omitted_elements: int
    omitted_relationships: int
    omitted_rules: int

    @classmethod
    def from_domain(cls, metadata: AnalysisMetadata) -> AnalysisMetadataOutput:
        return cls(
            provider=metadata.provider,
            model=metadata.model,
            prompt_version=metadata.prompt_version,
            response_format=metadata.response_format,
            duration_ms=metadata.duration_ms,
            input_tokens=metadata.input_tokens,
            output_tokens=metadata.output_tokens,
            total_tokens=metadata.total_tokens,
            reasoning_tokens=metadata.reasoning_tokens,
            finish_reason=metadata.finish_reason,
            content_characters=metadata.content_characters,
            reasoning_characters=metadata.reasoning_characters,
            max_output_tokens=metadata.max_output_tokens,
            context_characters=metadata.context_characters,
            context_truncated=metadata.context_truncated,
            omitted_elements=metadata.omitted_elements,
            omitted_relationships=metadata.omitted_relationships,
            omitted_rules=metadata.omitted_rules,
        )


class AnalysisReportOutput(_OutputModel):
    status: AnalysisStatus
    summary: str
    overall_assessment: OverallAssessment | None
    error_code: AnalysisErrorCode | None
    error_message: str | None
    metadata: AnalysisMetadataOutput
    risks: list[RiskOutput]
    recommendations: list[RecommendationOutput]
    observations: list[ObservationOutput]
    hypotheses: list[HypothesisOutput]
    missing_information: list[MissingInformationOutput]
    grounding_warnings: list[GroundingWarningOutput]
    context_warnings: list[str]

    @classmethod
    def from_domain(cls, report: ArchitectureAnalysisReport) -> AnalysisReportOutput:
        return cls(
            status=report.status,
            summary=report.summary,
            overall_assessment=report.overall_assessment,
            error_code=report.error_code,
            error_message=report.error_message,
            metadata=AnalysisMetadataOutput.from_domain(report.metadata),
            risks=[RiskOutput.from_domain(risk) for risk in report.risks],
            recommendations=[
                RecommendationOutput.from_domain(recommendation)
                for recommendation in report.recommendations
            ],
            observations=[
                ObservationOutput.from_domain(observation) for observation in report.observations
            ],
            hypotheses=[
                HypothesisOutput.from_domain(hypothesis) for hypothesis in report.hypotheses
            ],
            missing_information=[
                MissingInformationOutput.from_domain(item) for item in report.missing_information
            ],
            grounding_warnings=[
                GroundingWarningOutput.from_domain(warning) for warning in report.grounding_warnings
            ],
            context_warnings=list(report.context_warnings),
        )


class M3SummaryOutput(_OutputModel):
    workspace_id: str | None
    workspace_name: str
    global_status: GlobalStatus
    quality_gate_status: GateStatus
    rules_evaluated: int
    failed: int
    blocking_rule_ids: list[str]

    @classmethod
    def from_report(cls, report: EvaluationReport) -> M3SummaryOutput:
        return cls(
            workspace_id=report.workspace.id,
            workspace_name=report.workspace.name,
            global_status=report.global_status,
            quality_gate_status=report.quality_gate.status,
            rules_evaluated=report.summary.rules_evaluated,
            failed=report.summary.failed,
            blocking_rule_ids=list(report.quality_gate.blocking_rule_ids),
        )


class AnalyzeArchitectureOutput(_OutputModel):
    workspace_id: str | None
    workspace_name: str
    m3_summary: M3SummaryOutput
    analysis: AnalysisReportOutput

    @classmethod
    def from_reports(
        cls,
        evaluation: EvaluationReport,
        analysis: ArchitectureAnalysisReport,
    ) -> AnalyzeArchitectureOutput:
        return cls(
            workspace_id=evaluation.workspace.id,
            workspace_name=evaluation.workspace.name,
            m3_summary=M3SummaryOutput.from_report(evaluation),
            analysis=AnalysisReportOutput.from_domain(analysis),
        )
