"""Structured qualitative analysis report, independent from any AI provider."""

from __future__ import annotations

from dataclasses import dataclass

from architecture_guardian.domain.analysis.enums import (
    AnalysisErrorCode,
    AnalysisSource,
    AnalysisStatus,
    OverallAssessment,
    RiskSeverity,
)
from architecture_guardian.domain.exceptions import DomainValidationError


def _require_text(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise DomainValidationError(f"{field_name} must not be empty")


def _validate_unique(values: tuple[str, ...], field_name: str) -> None:
    if len(set(values)) != len(values):
        raise DomainValidationError(f"{field_name} must be unique")
    for value in values:
        _require_text(value, field_name)


def _validate_confidence(value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DomainValidationError("Analysis confidence must be a number")
    if not 0.0 <= float(value) <= 1.0:
        raise DomainValidationError("Analysis confidence must be between 0 and 1")


@dataclass(frozen=True, slots=True)
class EvidenceReference:
    """A traceable reference supporting a risk or recommendation."""

    source: AnalysisSource
    description: str
    element_id: str | None = None
    relationship_id: str | None = None
    rule_id: str | None = None

    def __post_init__(self) -> None:
        _require_text(self.description, "Evidence description")
        for field_name in ("element_id", "relationship_id", "rule_id"):
            value = getattr(self, field_name)
            if value is not None:
                _require_text(value, f"Evidence {field_name}")
        if self.source is AnalysisSource.M3_RULE_RESULT and self.rule_id is None:
            raise DomainValidationError("M3 rule evidence requires a rule_id")
        if self.source is AnalysisSource.MODEL_OBSERVATION and not any(
            (self.element_id, self.relationship_id, self.rule_id)
        ):
            raise DomainValidationError(
                "Model observation evidence requires an element, relationship or rule reference"
            )


@dataclass(frozen=True, slots=True)
class ArchitectureRisk:
    """A qualitative risk identified by the AI and grounded by the application."""

    id: str
    title: str
    description: str
    severity: RiskSeverity
    confidence: float
    recommendation: str
    affected_element_ids: tuple[str, ...] = ()
    affected_relationship_ids: tuple[str, ...] = ()
    related_rule_ids: tuple[str, ...] = ()
    evidence: tuple[EvidenceReference, ...] = ()
    grounded: bool = False

    def __post_init__(self) -> None:
        for field_name in ("id", "title", "description", "recommendation"):
            _require_text(str(getattr(self, field_name)), f"Risk {field_name}")
        _validate_confidence(self.confidence)
        _validate_unique(self.affected_element_ids, "Risk affected element ids")
        _validate_unique(self.affected_relationship_ids, "Risk affected relationship ids")
        _validate_unique(self.related_rule_ids, "Risk related rule ids")


@dataclass(frozen=True, slots=True)
class ArchitectureRecommendation:
    """A qualitative recommendation linked to risks and deterministic evidence."""

    id: str
    title: str
    description: str
    priority: RiskSeverity
    related_risk_ids: tuple[str, ...] = ()
    related_rule_ids: tuple[str, ...] = ()
    affected_element_ids: tuple[str, ...] = ()
    affected_relationship_ids: tuple[str, ...] = ()
    evidence: tuple[EvidenceReference, ...] = ()
    grounded: bool = False

    def __post_init__(self) -> None:
        for field_name in ("id", "title", "description"):
            _require_text(str(getattr(self, field_name)), f"Recommendation {field_name}")
        _validate_unique(self.related_risk_ids, "Recommendation related risk ids")
        _validate_unique(self.related_rule_ids, "Recommendation related rule ids")
        _validate_unique(self.affected_element_ids, "Recommendation affected element ids")
        _validate_unique(
            self.affected_relationship_ids,
            "Recommendation affected relationship ids",
        )


@dataclass(frozen=True, slots=True)
class AnalysisObservation:
    """A factual observation tied to the model or to M3 results."""

    id: str
    text: str
    source: AnalysisSource
    element_ids: tuple[str, ...] = ()
    relationship_ids: tuple[str, ...] = ()
    rule_ids: tuple[str, ...] = ()
    grounded: bool = False

    def __post_init__(self) -> None:
        _require_text(self.id, "Observation id")
        _require_text(self.text, "Observation text")
        _validate_unique(self.element_ids, "Observation element ids")
        _validate_unique(self.relationship_ids, "Observation relationship ids")
        _validate_unique(self.rule_ids, "Observation rule ids")


@dataclass(frozen=True, slots=True)
class AnalysisHypothesis:
    """An explicitly labeled AI inference, never presented as proof."""

    id: str
    text: str
    rationale: str
    element_ids: tuple[str, ...] = ()
    relationship_ids: tuple[str, ...] = ()
    rule_ids: tuple[str, ...] = ()
    grounded: bool = False

    def __post_init__(self) -> None:
        _require_text(self.id, "Hypothesis id")
        _require_text(self.text, "Hypothesis text")
        _require_text(self.rationale, "Hypothesis rationale")
        _validate_unique(self.element_ids, "Hypothesis element ids")
        _validate_unique(self.relationship_ids, "Hypothesis relationship ids")
        _validate_unique(self.rule_ids, "Hypothesis rule ids")


@dataclass(frozen=True, slots=True)
class MissingInformation:
    """Information absent from the model that limits the analysis."""

    id: str
    description: str
    impact: str
    element_ids: tuple[str, ...] = ()
    relationship_ids: tuple[str, ...] = ()
    rule_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _require_text(self.id, "Missing information id")
        _require_text(self.description, "Missing information description")
        _require_text(self.impact, "Missing information impact")
        _validate_unique(self.element_ids, "Missing information element ids")
        _validate_unique(self.relationship_ids, "Missing information relationship ids")
        _validate_unique(self.rule_ids, "Missing information rule ids")


@dataclass(frozen=True, slots=True)
class GroundingWarning:
    """A reference removed or corrected by the application grounding pass."""

    code: str
    message: str
    reference: str | None = None

    def __post_init__(self) -> None:
        _require_text(self.code, "Grounding warning code")
        _require_text(self.message, "Grounding warning message")
        if self.reference is not None:
            _require_text(self.reference, "Grounding warning reference")


@dataclass(frozen=True, slots=True)
class AnalysisMetadata:
    """Provider and context provenance for one analysis attempt.

    ``context_characters`` is the length of the exact serialized architecture
    context JSON block included in the provider request. It excludes the system
    prompt, user instructions, nonce delimiters, HTTP headers and the model
    response. It is 0 when no provider request was attempted.

    ``finish_reason``, ``content_characters``, ``reasoning_characters`` and
    ``reasoning_tokens`` are safe provider diagnostics. They never contain the
    response text itself.
    """

    provider: str
    model: str
    prompt_version: str
    response_format: str
    duration_ms: int = 0
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    reasoning_tokens: int | None = None
    finish_reason: str | None = None
    content_characters: int | None = None
    reasoning_characters: int | None = None
    max_output_tokens: int | None = None
    context_characters: int = 0
    context_truncated: bool = False
    omitted_elements: int = 0
    omitted_relationships: int = 0
    omitted_rules: int = 0

    def __post_init__(self) -> None:
        for field_name in ("provider", "model", "prompt_version", "response_format"):
            _require_text(str(getattr(self, field_name)), f"Analysis metadata {field_name}")
        if self.duration_ms < 0:
            raise DomainValidationError("Analysis duration must not be negative")
        for field_name in (
            "input_tokens",
            "output_tokens",
            "total_tokens",
            "reasoning_tokens",
            "content_characters",
            "reasoning_characters",
        ):
            value = getattr(self, field_name)
            if value is not None and value < 0:
                raise DomainValidationError(f"Analysis {field_name} must not be negative")
        if self.finish_reason is not None:
            _require_text(self.finish_reason, "Analysis finish_reason")
        if self.max_output_tokens is not None and self.max_output_tokens <= 0:
            raise DomainValidationError("Analysis max_output_tokens must be positive")
        if self.context_characters < 0:
            raise DomainValidationError("Analysis context characters must not be negative")
        for field_name in (
            "omitted_elements",
            "omitted_relationships",
            "omitted_rules",
        ):
            if getattr(self, field_name) < 0:
                raise DomainValidationError(f"Analysis {field_name} must not be negative")


@dataclass(frozen=True, slots=True)
class ArchitectureAnalysisReport:
    """Complete result of one optional AI analysis, separate from M3."""

    status: AnalysisStatus
    summary: str
    metadata: AnalysisMetadata
    overall_assessment: OverallAssessment | None = None
    risks: tuple[ArchitectureRisk, ...] = ()
    recommendations: tuple[ArchitectureRecommendation, ...] = ()
    observations: tuple[AnalysisObservation, ...] = ()
    hypotheses: tuple[AnalysisHypothesis, ...] = ()
    missing_information: tuple[MissingInformation, ...] = ()
    grounding_warnings: tuple[GroundingWarning, ...] = ()
    context_warnings: tuple[str, ...] = ()
    error_code: AnalysisErrorCode | None = None
    error_message: str | None = None

    def __post_init__(self) -> None:
        _require_text(self.summary, "Analysis summary")
        _validate_unique(tuple(risk.id for risk in self.risks), "Risk ids")
        _validate_unique(
            tuple(recommendation.id for recommendation in self.recommendations),
            "Recommendation ids",
        )
        _validate_unique(
            tuple(observation.id for observation in self.observations),
            "Observation ids",
        )
        _validate_unique(
            tuple(hypothesis.id for hypothesis in self.hypotheses),
            "Hypothesis ids",
        )
        _validate_unique(
            tuple(item.id for item in self.missing_information),
            "Missing information ids",
        )
        for warning in self.context_warnings:
            _require_text(warning, "Analysis context warning")

        if self.status is AnalysisStatus.COMPLETED:
            if self.overall_assessment is None:
                raise DomainValidationError("Completed analysis requires an overall assessment")
            if self.error_code is not None or self.error_message is not None:
                raise DomainValidationError("Completed analysis must not carry an error")
            return

        if self.overall_assessment is not None:
            raise DomainValidationError("Non-completed analysis must not carry an assessment")
        if self.error_code is None:
            raise DomainValidationError("Non-completed analysis requires an error code")
        if self.error_message is None or not self.error_message.strip():
            raise DomainValidationError("Non-completed analysis requires an error message")
        if any(
            (
                self.risks,
                self.recommendations,
                self.observations,
                self.hypotheses,
                self.missing_information,
            )
        ):
            raise DomainValidationError("Non-completed analysis must not contain findings")
