"""Pydantic mirror of the public JSON report contract.

The JSON renderer remains the source of truth. These models validate and
document the exact same payload for the REST interface and OpenAPI.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from architecture_guardian.domain.analysis import (
    AnalysisErrorCode,
    AnalysisSource,
    AnalysisStatus,
    OverallAssessment,
    RiskSeverity,
)
from architecture_guardian.domain.diagnostics import DiagnosticCode, DiagnosticSeverity
from architecture_guardian.domain.model import ElementType, ViewType
from architecture_guardian.domain.rules.enums import (
    EvaluationStatus,
    FindingSubject,
    GateStatus,
    GlobalStatus,
    Severity,
)


class _ReportModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ApplicationReport(_ReportModel):
    name: str
    version: str
    environment: str


class ArchitectureCounts(_ReportModel):
    elements: int
    relationships: int
    views: int


class ViewReport(_ReportModel):
    key: str
    name: str
    type: ViewType
    environment: str | None


class ElementReport(_ReportModel):
    id: str = Field(description="Internal element identifier used by relationships and views.")
    architecture_id: str | None = Field(
        description="Optional stable identifier declared by the architecture.id property."
    )
    type: ElementType = Field(description="C4 or deployment element type.")
    name: str = Field(description="Element name from the C4 model.")
    description: str = Field(description="Element description, possibly empty.")
    technology: str = Field(description="Declared technology, possibly empty.")
    parent_id: str | None = Field(description="Internal identifier of the parent element, or null.")


class RelationshipReport(_ReportModel):
    id: str = Field(description="Internal relationship identifier.")
    architecture_id: str | None = Field(
        description="Optional stable identifier declared by the architecture.id property."
    )
    source_id: str = Field(description="Internal identifier of the source element.")
    destination_id: str = Field(description="Internal identifier of the destination element.")
    description: str = Field(description="Relationship description, possibly empty.")
    technology: str = Field(description="Declared technology or protocol, possibly empty.")


class ArchitectureReport(_ReportModel):
    id: str | None
    name: str
    description: str
    source_path: str
    counts: ArchitectureCounts
    elements_by_type: dict[str, int]
    views: list[ViewReport]
    elements: list[ElementReport] = Field(description="C4 elements sorted deterministically by id.")
    relationships: list[RelationshipReport] = Field(
        description="C4 relationships sorted deterministically by id."
    )


class DiagnosticReport(_ReportModel):
    code: DiagnosticCode
    severity: DiagnosticSeverity
    message: str
    path: str


class QualityGateReport(_ReportModel):
    status: GateStatus
    blocking_severities: list[Severity]
    blocking_rule_ids: list[str]
    fail_on_inconclusive: bool
    reason: str


class EvaluationSummaryReport(_ReportModel):
    rules_evaluated: int
    passed: int
    failed: int
    inconclusive: int
    not_applicable: int
    errors: int
    violations_by_severity: dict[str, int]


class FindingReport(_ReportModel):
    subject: FindingSubject
    subject_id: str | None
    message: str
    context: dict[str, str]


class RuleResultReport(_ReportModel):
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
    findings: list[FindingReport]


class DeterministicValidationReport(_ReportModel):
    global_status: GlobalStatus
    quality_gate: QualityGateReport
    summary: EvaluationSummaryReport
    results: list[RuleResultReport]
    disabled_rule_ids: list[str]


class EvidenceReport(_ReportModel):
    source: AnalysisSource
    description: str
    element_id: str | None
    relationship_id: str | None
    rule_id: str | None


class RiskReport(_ReportModel):
    id: str
    title: str
    description: str
    severity: RiskSeverity
    confidence: float
    recommendation: str
    affected_element_ids: list[str]
    affected_relationship_ids: list[str]
    related_rule_ids: list[str]
    evidence: list[EvidenceReport]
    grounded: bool


class RecommendationReport(_ReportModel):
    id: str
    title: str
    description: str
    priority: RiskSeverity
    related_risk_ids: list[str]
    related_rule_ids: list[str]
    affected_element_ids: list[str]
    affected_relationship_ids: list[str]
    evidence: list[EvidenceReport]
    grounded: bool


class ObservationReport(_ReportModel):
    id: str
    text: str
    source: AnalysisSource
    element_ids: list[str]
    relationship_ids: list[str]
    rule_ids: list[str]
    grounded: bool


class HypothesisReport(_ReportModel):
    id: str
    text: str
    rationale: str
    element_ids: list[str]
    relationship_ids: list[str]
    rule_ids: list[str]
    grounded: bool


class MissingInformationReport(_ReportModel):
    id: str
    description: str
    impact: str
    element_ids: list[str]
    relationship_ids: list[str]
    rule_ids: list[str]


class GroundingWarningReport(_ReportModel):
    code: str
    message: str
    reference: str | None


class AnalysisMetadataReport(_ReportModel):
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


class AiAnalysisReport(_ReportModel):
    status: AnalysisStatus
    summary: str
    overall_assessment: OverallAssessment | None
    error_code: AnalysisErrorCode | None
    error_message: str | None
    metadata: AnalysisMetadataReport
    context_warnings: list[str]
    grounding_warnings: list[GroundingWarningReport]
    risks: list[RiskReport]
    recommendations: list[RecommendationReport]
    observations: list[ObservationReport]
    hypotheses: list[HypothesisReport]
    missing_information: list[MissingInformationReport]


class ReportResponse(_ReportModel):
    schema_version: Literal["1.1"]
    generated_at: str
    application: ApplicationReport
    analysis_type: Literal["load", "evaluate", "analyze"]
    architecture: ArchitectureReport
    structurizr_version: str | None
    mapping_diagnostics: list[DiagnosticReport]
    deterministic_validation: DeterministicValidationReport | None
    ai_analysis: AiAnalysisReport | None
