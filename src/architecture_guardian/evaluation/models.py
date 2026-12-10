"""Dataset schemas and serializable evaluation result models."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from architecture_guardian.domain.analysis import ArchitectureAnalysisReport


class DatasetCaseError(Exception):
    """A dataset item cannot be interpreted safely."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class CaseStatus(StrEnum):
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    REFUSED = "REFUSED"
    DATASET_INVALID = "DATASET_INVALID"


class _StrictEnvelope(BaseModel):
    model_config = ConfigDict(extra="ignore")


class SyntheticElement(_StrictEnvelope):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    type: str = Field(min_length=1)
    parent: str | None = None


class SyntheticRelationship(_StrictEnvelope):
    source: str = Field(min_length=1)
    destination: str = Field(min_length=1)
    description: str = ""


class SyntheticArchitecture(_StrictEnvelope):
    elements: list[SyntheticElement] = Field(default_factory=list)
    relationships: list[SyntheticRelationship] = Field(default_factory=list)


class EvaluationContext(_StrictEnvelope):
    analysis_type: str | None = None
    expected_concern: str | None = None


class CasePayload(_StrictEnvelope):
    case_id: str = Field(min_length=1)
    scenario: str = ""
    description: str = ""
    architecture: SyntheticArchitecture
    evaluation_context: EvaluationContext | None = None


class ExpectedRisk(_StrictEnvelope):
    title: str = Field(min_length=1)
    category: str = ""
    evidence: str = ""
    severity: str = ""
    recommendation: str = ""


class ExpectedPayload(_StrictEnvelope):
    expected_risks: list[ExpectedRisk] = Field(default_factory=list)
    expected_severity: str = "NONE"
    grounding_required: bool = True
    expected_risk_count: int = Field(default=0, ge=0)


class CaseMetadata(_StrictEnvelope):
    module: str = "M4"
    category: str = ""
    difficulty: str = ""
    dataset_version: str = ""
    evaluation_criteria: list[str] = Field(default_factory=list)


@dataclass(frozen=True, slots=True)
class DatasetCase:
    item_id: str
    payload: CasePayload
    expected: ExpectedPayload
    metadata: CaseMetadata


class ActualEvidence:
    """Serializable evidence from the M4 report."""

    def __init__(
        self,
        *,
        source: str,
        description: str,
        element_id: str | None,
        relationship_id: str | None,
        rule_id: str | None,
    ) -> None:
        self.source = source
        self.description = description
        self.element_id = element_id
        self.relationship_id = relationship_id
        self.rule_id = rule_id

    def to_payload(self) -> dict[str, object]:
        return {
            "source": self.source,
            "description": self.description,
            "element_id": self.element_id,
            "relationship_id": self.relationship_id,
            "rule_id": self.rule_id,
        }

    @classmethod
    def from_payload(cls, data: Mapping[str, object]) -> ActualEvidence:
        return cls(
            source=str(data.get("source", "")),
            description=str(data.get("description", "")),
            element_id=_optional_str(data.get("element_id")),
            relationship_id=_optional_str(data.get("relationship_id")),
            rule_id=_optional_str(data.get("rule_id")),
        )


@dataclass(frozen=True, slots=True)
class ActualRisk:
    title: str
    description: str
    severity: str
    confidence: float
    recommendation: str
    affected_element_ids: tuple[str, ...] = ()
    affected_relationship_ids: tuple[str, ...] = ()
    related_rule_ids: tuple[str, ...] = ()
    grounded: bool = False
    evidence: tuple[ActualEvidence, ...] = ()

    def to_payload(self) -> dict[str, object]:
        return {
            "title": self.title,
            "description": self.description,
            "severity": self.severity,
            "confidence": self.confidence,
            "recommendation": self.recommendation,
            "affected_element_ids": list(self.affected_element_ids),
            "affected_relationship_ids": list(self.affected_relationship_ids),
            "related_rule_ids": list(self.related_rule_ids),
            "grounded": self.grounded,
            "evidence": [item.to_payload() for item in self.evidence],
        }

    @classmethod
    def from_payload(cls, data: Mapping[str, object]) -> ActualRisk:
        evidence = data.get("evidence")
        return cls(
            title=str(data.get("title", "")),
            description=str(data.get("description", "")),
            severity=str(data.get("severity", "")),
            confidence=_as_float(data.get("confidence"), 0.0),
            recommendation=str(data.get("recommendation", "")),
            affected_element_ids=_str_tuple(data.get("affected_element_ids")),
            affected_relationship_ids=_str_tuple(data.get("affected_relationship_ids")),
            related_rule_ids=_str_tuple(data.get("related_rule_ids")),
            grounded=bool(data.get("grounded", False)),
            evidence=tuple(
                ActualEvidence.from_payload(item) for item in evidence if isinstance(item, Mapping)
            )
            if isinstance(evidence, list)
            else (),
        )


@dataclass(frozen=True, slots=True)
class ActualRecommendation:
    id: str
    title: str
    description: str
    priority: str
    related_risk_ids: tuple[str, ...] = ()
    related_rule_ids: tuple[str, ...] = ()
    affected_element_ids: tuple[str, ...] = ()
    affected_relationship_ids: tuple[str, ...] = ()
    grounded: bool = False

    def to_payload(self) -> dict[str, object]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "related_risk_ids": list(self.related_risk_ids),
            "related_rule_ids": list(self.related_rule_ids),
            "affected_element_ids": list(self.affected_element_ids),
            "affected_relationship_ids": list(self.affected_relationship_ids),
            "grounded": self.grounded,
        }

    @classmethod
    def from_payload(cls, data: Mapping[str, object]) -> ActualRecommendation:
        return cls(
            id=str(data.get("id", "")),
            title=str(data.get("title", "")),
            description=str(data.get("description", "")),
            priority=str(data.get("priority", "")),
            related_risk_ids=_str_tuple(data.get("related_risk_ids")),
            related_rule_ids=_str_tuple(data.get("related_rule_ids")),
            affected_element_ids=_str_tuple(data.get("affected_element_ids")),
            affected_relationship_ids=_str_tuple(data.get("affected_relationship_ids")),
            grounded=bool(data.get("grounded", False)),
        )


@dataclass(frozen=True, slots=True)
class CaseAnalysis:
    status: str
    provider: str
    model: str
    prompt_version: str
    response_format: str
    duration_ms: int
    summary: str
    overall_assessment: str | None
    risks: tuple[ActualRisk, ...] = ()
    recommendations: tuple[ActualRecommendation, ...] = ()
    error_code: str | None = None
    error_type: str | None = None
    grounding_warning_count: int = 0
    context_warnings: tuple[str, ...] = ()
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    reasoning_tokens: int | None = None
    context_characters: int = 0
    finish_reason: str | None = None
    content_characters: int | None = None
    max_output_tokens: int | None = None
    validation_stage: str | None = None
    invalid_fields: tuple[str, ...] = ()
    diagnostic_code: str | None = None

    def to_payload(self) -> dict[str, object]:
        return {
            "status": self.status,
            "provider": self.provider,
            "model": self.model,
            "prompt_version": self.prompt_version,
            "response_format": self.response_format,
            "duration_ms": self.duration_ms,
            "summary": self.summary,
            "overall_assessment": self.overall_assessment,
            "risks": [risk.to_payload() for risk in self.risks],
            "recommendations": [
                recommendation.to_payload() for recommendation in self.recommendations
            ],
            "error_code": self.error_code,
            "error_type": self.error_type,
            "grounding_warning_count": self.grounding_warning_count,
            "context_warnings": list(self.context_warnings),
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "reasoning_tokens": self.reasoning_tokens,
            "context_characters": self.context_characters,
            "finish_reason": self.finish_reason,
            "content_characters": self.content_characters,
            "max_output_tokens": self.max_output_tokens,
            "validation_stage": self.validation_stage,
            "invalid_fields": list(self.invalid_fields),
            "diagnostic_code": self.diagnostic_code,
        }

    @classmethod
    def from_report(cls, report: ArchitectureAnalysisReport) -> CaseAnalysis:
        diagnostic = parse_provider_diagnostic(report.error_message)
        return cls(
            status=report.status.value,
            provider=report.metadata.provider,
            model=report.metadata.model,
            prompt_version=report.metadata.prompt_version,
            response_format=report.metadata.response_format,
            duration_ms=report.metadata.duration_ms,
            summary=report.summary,
            overall_assessment=(
                report.overall_assessment.value if report.overall_assessment is not None else None
            ),
            risks=tuple(
                ActualRisk(
                    title=risk.title,
                    description=risk.description,
                    severity=risk.severity.value,
                    confidence=risk.confidence,
                    recommendation=risk.recommendation,
                    affected_element_ids=risk.affected_element_ids,
                    affected_relationship_ids=risk.affected_relationship_ids,
                    related_rule_ids=risk.related_rule_ids,
                    grounded=risk.grounded,
                    evidence=tuple(
                        ActualEvidence(
                            source=evidence.source.value,
                            description=evidence.description,
                            element_id=evidence.element_id,
                            relationship_id=evidence.relationship_id,
                            rule_id=evidence.rule_id,
                        )
                        for evidence in risk.evidence
                    ),
                )
                for risk in report.risks
            ),
            recommendations=tuple(
                ActualRecommendation(
                    id=recommendation.id,
                    title=recommendation.title,
                    description=recommendation.description,
                    priority=recommendation.priority.value,
                    related_risk_ids=recommendation.related_risk_ids,
                    related_rule_ids=recommendation.related_rule_ids,
                    affected_element_ids=recommendation.affected_element_ids,
                    affected_relationship_ids=recommendation.affected_relationship_ids,
                    grounded=recommendation.grounded,
                )
                for recommendation in report.recommendations
            ),
            error_code=report.error_code.value if report.error_code is not None else None,
            error_type=report.error_code.value if report.error_code is not None else None,
            grounding_warning_count=len(report.grounding_warnings),
            context_warnings=report.context_warnings,
            input_tokens=report.metadata.input_tokens,
            output_tokens=report.metadata.output_tokens,
            total_tokens=report.metadata.total_tokens,
            reasoning_tokens=report.metadata.reasoning_tokens,
            context_characters=report.metadata.context_characters,
            finish_reason=report.metadata.finish_reason,
            content_characters=report.metadata.content_characters,
            max_output_tokens=report.metadata.max_output_tokens,
            validation_stage=diagnostic.stage if diagnostic is not None else None,
            invalid_fields=diagnostic.fields if diagnostic is not None else (),
            diagnostic_code=diagnostic.code if diagnostic is not None else None,
        )

    @classmethod
    def from_payload(cls, data: Mapping[str, object]) -> CaseAnalysis:
        risks = data.get("risks")
        recommendations = data.get("recommendations")
        warnings = data.get("context_warnings")
        return cls(
            status=str(data.get("status", "")),
            provider=str(data.get("provider", "")),
            model=str(data.get("model", "")),
            prompt_version=str(data.get("prompt_version", "")),
            response_format=str(data.get("response_format", "")),
            duration_ms=_as_int(data.get("duration_ms"), 0),
            summary=str(data.get("summary", "")),
            overall_assessment=_optional_str(data.get("overall_assessment")),
            risks=tuple(
                ActualRisk.from_payload(item) for item in risks if isinstance(item, Mapping)
            )
            if isinstance(risks, list)
            else (),
            recommendations=tuple(
                ActualRecommendation.from_payload(item)
                for item in recommendations
                if isinstance(item, Mapping)
            )
            if isinstance(recommendations, list)
            else (),
            error_code=_optional_str(data.get("error_code")),
            error_type=_optional_str(data.get("error_type")),
            grounding_warning_count=_as_int(
                data.get("grounding_warning_count"),
                0,
            ),
            context_warnings=_str_tuple(warnings),
            input_tokens=_optional_int(data.get("input_tokens")),
            output_tokens=_optional_int(data.get("output_tokens")),
            total_tokens=_optional_int(data.get("total_tokens")),
            reasoning_tokens=_optional_int(data.get("reasoning_tokens")),
            context_characters=_as_int(data.get("context_characters"), 0),
            finish_reason=_optional_str(data.get("finish_reason")),
            content_characters=_optional_int(data.get("content_characters")),
            max_output_tokens=_optional_int(data.get("max_output_tokens")),
            validation_stage=_optional_str(data.get("validation_stage")),
            invalid_fields=_str_tuple(data.get("invalid_fields")),
            diagnostic_code=_optional_str(data.get("diagnostic_code")),
        )


@dataclass(frozen=True, slots=True)
class CaseResult:
    case_id: str
    status: CaseStatus
    duration_ms: int
    error_code: str | None = None
    error_type: str | None = None
    finish_reason: str | None = None
    content_characters: int | None = None
    max_output_tokens: int | None = None
    validation_stage: str | None = None
    invalid_fields: tuple[str, ...] = ()
    diagnostic_code: str | None = None
    analysis: CaseAnalysis | None = None
    warnings: tuple[str, ...] = ()
    dataset_errors: tuple[str, ...] = ()

    def to_payload(self) -> dict[str, object]:
        return {
            "case_id": self.case_id,
            "status": self.status.value,
            "duration_ms": self.duration_ms,
            "error_code": self.error_code,
            "error_type": self.error_type,
            "finish_reason": self.finish_reason,
            "content_characters": self.content_characters,
            "max_output_tokens": self.max_output_tokens,
            "validation_stage": self.validation_stage,
            "invalid_fields": list(self.invalid_fields),
            "diagnostic_code": self.diagnostic_code,
            "analysis": self.analysis.to_payload() if self.analysis is not None else None,
            "warnings": list(self.warnings),
            "dataset_errors": list(self.dataset_errors),
        }

    @classmethod
    def from_payload(cls, data: Mapping[str, object]) -> CaseResult:
        raw_analysis = data.get("analysis")
        return cls(
            case_id=str(data.get("case_id", "")),
            status=CaseStatus(str(data.get("status", CaseStatus.FAILED.value))),
            duration_ms=_as_int(data.get("duration_ms"), 0),
            error_code=_optional_str(data.get("error_code")),
            error_type=_optional_str(data.get("error_type")),
            finish_reason=_optional_str(data.get("finish_reason")),
            content_characters=_optional_int(data.get("content_characters")),
            max_output_tokens=_optional_int(data.get("max_output_tokens")),
            validation_stage=_optional_str(data.get("validation_stage")),
            invalid_fields=_str_tuple(data.get("invalid_fields")),
            diagnostic_code=_optional_str(data.get("diagnostic_code")),
            analysis=(
                CaseAnalysis.from_payload(raw_analysis)
                if isinstance(raw_analysis, Mapping)
                else None
            ),
            warnings=_str_tuple(data.get("warnings")),
            dataset_errors=_str_tuple(data.get("dataset_errors")),
        )


@dataclass(frozen=True, slots=True)
class ProviderDiagnostic:
    code: str
    stage: str
    fields: tuple[str, ...]


_DIAGNOSTIC_PATTERN = re.compile(r"\[diagnostic=(\{.*\})\]\s*$")


def parse_provider_diagnostic(error_message: str | None) -> ProviderDiagnostic | None:
    """Extract the safe diagnostic trailer emitted by the AI provider."""
    if not error_message:
        return None
    match = _DIAGNOSTIC_PATTERN.search(error_message)
    if match is None:
        return None
    try:
        data = json.loads(match.group(1))
    except json.JSONDecodeError:
        return None
    if not isinstance(data, Mapping):
        return None
    code = data.get("code")
    stage = data.get("stage")
    raw_fields = data.get("fields")
    if not isinstance(code, str) or not isinstance(stage, str):
        return None
    fields = _str_tuple(raw_fields)
    return ProviderDiagnostic(code=code, stage=stage, fields=fields)


def parse_dataset_case(
    *,
    item_id: str,
    raw_input: object,
    raw_expected: object,
    raw_metadata: object,
) -> DatasetCase:
    """Parse one Langfuse item, tolerating the observed double wrapping."""
    try:
        payload = CasePayload.model_validate(_unwrap(raw_input, "input"))
        expected = ExpectedPayload.model_validate(_unwrap(raw_expected, "expected_output"))
        metadata = CaseMetadata.model_validate(_unwrap(raw_metadata, "metadata"))
    except ValidationError as error:
        raise DatasetCaseError(
            "DATASET_INVALID_ITEM",
            f"Dataset item {item_id} does not match the expected schema.",
        ) from error
    return DatasetCase(
        item_id=item_id,
        payload=payload,
        expected=expected,
        metadata=metadata,
    )


def _unwrap(value: object, key: str) -> object:
    if isinstance(value, Mapping) and key in value and isinstance(value[key], Mapping):
        return value[key]
    return value


def _optional_str(value: object) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def _optional_int(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _as_int(value: object, default: int) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else default


def _as_float(value: object, default: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    return float(value)


def _str_tuple(value: object) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(item for item in value if isinstance(item, str) and item.strip())
