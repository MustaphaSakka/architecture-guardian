"""Build safe, redacted and bounded context for qualitative AI analysis."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, replace

from architecture_guardian.application.exceptions import ArchitectureAnalysisError
from architecture_guardian.application.services.analysis_payload import (
    analysis_request_characters,
)
from architecture_guardian.domain.analysis import (
    AnalysisElementContext,
    AnalysisErrorCode,
    AnalysisFindingContext,
    AnalysisRelationshipContext,
    AnalysisRuleContext,
    ArchitectureAnalysisRequest,
)
from architecture_guardian.domain.model import ArchitectureModel, Element, Relationship
from architecture_guardian.domain.rules.relationship_origin import (
    RelationshipOrigin,
    classify_relationship,
)
from architecture_guardian.domain.rules.report import EvaluationReport
from architecture_guardian.domain.rules.results import RuleResult

_REDACTED = "[REDACTED]"
_TRUNCATION_MARKER = " [truncated]"
_SENSITIVE_KEY_SUBSTRINGS = (
    "password",
    "passwd",
    "secret",
    "token",
    "connection_string",
    "credential",
    "authorization",
)
_SENSITIVE_TEXT_PATTERN = re.compile(
    r"(?i)\b(password|passwd|secret|token|api[_-]?key|connection_string|authorization)"
    r"\b\s*[=:]\s*[^\s,;]+"
)
_ENV_SECRET_PATTERN = re.compile(
    r"(?i)\b[A-Z0-9_]*(?:API[_-]?KEY|TOKEN|SECRET|PASSWORD)\b\s*[=:]\s*[^\s,;]+"
)
_BEARER_PATTERN = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/-]{8,}")


@dataclass(frozen=True, slots=True)
class AnalysisContextLimits:
    """Configuration for safe context construction."""

    max_input_chars: int = 60_000
    include_descriptions: bool = True
    include_properties: bool = True
    max_description_chars: int = 2_000
    max_property_value_chars: int = 500
    max_properties_per_element: int = 50

    def __post_init__(self) -> None:
        for field_name in (
            "max_input_chars",
            "max_description_chars",
            "max_property_value_chars",
            "max_properties_per_element",
        ):
            if getattr(self, field_name) <= 0:
                raise ValueError(f"{field_name} must be positive")


@dataclass(slots=True)
class _RedactionStats:
    descriptions_truncated: int = 0
    text_values_truncated: int = 0
    property_values_truncated: int = 0
    property_values_omitted: int = 0
    property_values_redacted: int = 0
    text_values_redacted: int = 0


@dataclass(frozen=True, slots=True)
class _Candidate:
    request: ArchitectureAnalysisRequest
    stats: _RedactionStats
    include_findings: bool
    level: str


def is_sensitive_property_key(key: str) -> bool:
    """Return whether a property key denotes a credential or secret."""
    normalized = re.sub(r"[^a-z0-9]+", "_", key.strip().lower()).strip("_")
    if any(marker in normalized for marker in _SENSITIVE_KEY_SUBSTRINGS):
        return True
    return any(
        part == "key" or part.endswith("_key") or part.startswith("key_")
        for part in normalized.split("_")
    )


def redact_sensitive_text(value: str) -> tuple[str, bool]:
    """Redact common credential assignments and bearer tokens from free text."""
    redacted = _ENV_SECRET_PATTERN.sub(
        lambda match: f"{match.group(0).split('=', 1)[0].split(':', 1)[0].strip()}={_REDACTED}",
        value,
    )
    redacted = _SENSITIVE_TEXT_PATTERN.sub(
        lambda match: f"{match.group(1)}={_REDACTED}",
        redacted,
    )
    redacted = _BEARER_PATTERN.sub(f"Bearer {_REDACTED}", redacted)
    return redacted, redacted != value


def _truncate(value: str, max_chars: int) -> tuple[str, bool]:
    if len(value) <= max_chars:
        return value, False
    if max_chars <= len(_TRUNCATION_MARKER):
        return value[:max_chars], True
    return value[: max_chars - len(_TRUNCATION_MARKER)] + _TRUNCATION_MARKER, True


class AnalysisContextBuilder:
    """Create a deterministic, bounded and redacted analysis request.

    The builder never reads files, environment variables or provider state. It
    only transforms the already-loaded workspace and the M3 evaluation report.
    """

    def __init__(self, limits: AnalysisContextLimits | None = None) -> None:
        self._limits = limits if limits is not None else AnalysisContextLimits()

    def build(self, report: EvaluationReport) -> ArchitectureAnalysisRequest:
        """Build the richest context that fits, or refuse when even minimal context is too large."""
        if not report.workspace.model.elements:
            raise ArchitectureAnalysisError(
                AnalysisErrorCode.AI_INSUFFICIENT_CONTEXT,
                "The workspace contains no element to analyze.",
            )

        full = self._candidate(
            report,
            level="full",
            include_descriptions=self._limits.include_descriptions,
            include_properties=self._limits.include_properties,
            max_description_chars=self._limits.max_description_chars,
            max_property_value_chars=self._limits.max_property_value_chars,
            max_properties_per_element=self._limits.max_properties_per_element,
            include_findings=True,
        )
        if full.request.context_characters <= self._limits.max_input_chars:
            return full.request

        compact = self._candidate(
            report,
            level="compact",
            include_descriptions=self._limits.include_descriptions,
            include_properties=self._limits.include_properties,
            max_description_chars=min(200, self._limits.max_description_chars),
            max_property_value_chars=min(120, self._limits.max_property_value_chars),
            max_properties_per_element=min(10, self._limits.max_properties_per_element),
            include_findings=True,
        )
        if compact.request.context_characters <= self._limits.max_input_chars:
            return compact.request

        minimal = self._candidate(
            report,
            level="minimal",
            include_descriptions=False,
            include_properties=False,
            max_description_chars=min(200, self._limits.max_description_chars),
            max_property_value_chars=min(120, self._limits.max_property_value_chars),
            max_properties_per_element=1,
            include_findings=False,
        )
        if minimal.request.context_characters <= self._limits.max_input_chars:
            return minimal.request

        raise ArchitectureAnalysisError(
            AnalysisErrorCode.AI_CONTEXT_TOO_LARGE,
            "The minimal architecture context exceeds the configured maximum input size.",
        )

    def _candidate(
        self,
        report: EvaluationReport,
        *,
        level: str,
        include_descriptions: bool,
        include_properties: bool,
        max_description_chars: int,
        max_property_value_chars: int,
        max_properties_per_element: int,
        include_findings: bool,
    ) -> _Candidate:
        stats = _RedactionStats()
        model = report.workspace.model
        workspace_name = self._clean_text(
            report.workspace.name,
            max_description_chars,
            stats,
        )
        workspace_description = (
            self._clean_text(report.workspace.description, max_description_chars, stats)
            if include_descriptions
            else ""
        )
        elements = tuple(
            self._element_context(
                element,
                include_descriptions=include_descriptions,
                include_properties=include_properties,
                max_description_chars=max_description_chars,
                max_property_value_chars=max_property_value_chars,
                max_properties_per_element=max_properties_per_element,
                stats=stats,
            )
            for element in model.elements
        )
        relationships = tuple(
            self._relationship_context(
                model,
                relationship,
                include_descriptions=include_descriptions,
                include_properties=include_properties,
                max_description_chars=max_description_chars,
                max_property_value_chars=max_property_value_chars,
                max_properties_per_element=max_properties_per_element,
                stats=stats,
            )
            for relationship in model.relationships
        )
        rules = tuple(
            self._rule_context(
                result,
                max_description_chars=max_description_chars,
                include_findings=include_findings,
                stats=stats,
            )
            for result in report.results
        )
        warnings = self._warnings(
            level=level,
            stats=stats,
            include_descriptions=include_descriptions,
            include_properties=include_properties,
            include_findings=include_findings,
        )
        truncated = bool(
            level != "full"
            or not include_descriptions
            or not include_properties
            or not include_findings
            or stats.descriptions_truncated
            or stats.text_values_truncated
            or stats.property_values_truncated
            or stats.property_values_omitted
        )
        request = ArchitectureAnalysisRequest(
            workspace_id=report.workspace.id,
            workspace_name=workspace_name,
            workspace_description=workspace_description,
            elements=elements,
            relationships=relationships,
            rule_results=rules,
            context_characters=0,
            context_truncated=truncated,
            warnings=warnings,
        )
        counted = replace(
            request,
            context_characters=analysis_request_characters(request),
        )
        return _Candidate(
            request=counted,
            stats=stats,
            include_findings=include_findings,
            level=level,
        )

    def _element_context(
        self,
        element: Element,
        *,
        include_descriptions: bool,
        include_properties: bool,
        max_description_chars: int,
        max_property_value_chars: int,
        max_properties_per_element: int,
        stats: _RedactionStats,
    ) -> AnalysisElementContext:
        description, description_truncated = (
            self._clean_description(element.description, max_description_chars, stats)
            if include_descriptions
            else ("", False)
        )
        properties, properties_omitted = self._properties(
            element.properties,
            include_properties=include_properties,
            max_property_value_chars=max_property_value_chars,
            max_properties=max_properties_per_element,
            stats=stats,
        )
        return AnalysisElementContext(
            id=element.id,
            name=self._clean_text(element.name, max_description_chars, stats),
            type=element.type,
            description=description,
            technology=self._clean_text(element.technology, max_property_value_chars, stats),
            tags=tuple(
                self._clean_text(tag, max_property_value_chars, stats)
                for tag in sorted(element.tags)
            ),
            properties=properties,
            parent_id=element.parent_id,
            architecture_id=element.architecture_id,
            instance_of_id=element.instance_of_id,
            environment=element.environment,
            description_truncated=description_truncated,
            properties_omitted=properties_omitted,
        )

    def _relationship_context(
        self,
        model: ArchitectureModel,
        relationship: Relationship,
        *,
        include_descriptions: bool,
        include_properties: bool,
        max_description_chars: int,
        max_property_value_chars: int,
        max_properties_per_element: int,
        stats: _RedactionStats,
    ) -> AnalysisRelationshipContext:
        description, description_truncated = (
            self._clean_description(relationship.description, max_description_chars, stats)
            if include_descriptions
            else ("", False)
        )
        properties, properties_omitted = self._properties(
            relationship.properties,
            include_properties=include_properties,
            max_property_value_chars=max_property_value_chars,
            max_properties=max_properties_per_element,
            stats=stats,
        )
        origin = classify_relationship(model, relationship)
        return AnalysisRelationshipContext(
            id=relationship.id,
            source_id=relationship.source_id,
            destination_id=relationship.destination_id,
            description=description,
            technology=self._clean_text(
                relationship.technology,
                max_property_value_chars,
                stats,
            ),
            tags=tuple(
                self._clean_text(tag, max_property_value_chars, stats)
                for tag in sorted(relationship.tags)
            ),
            properties=properties,
            origin=origin,
            evaluated_by_default_rules=origin is RelationshipOrigin.EXPLICIT,
            architecture_id=relationship.architecture_id,
            description_truncated=description_truncated,
            properties_omitted=properties_omitted,
        )

    def _rule_context(
        self,
        result: RuleResult,
        *,
        max_description_chars: int,
        include_findings: bool,
        stats: _RedactionStats,
    ) -> AnalysisRuleContext:
        return AnalysisRuleContext(
            rule_id=result.rule_id,
            rule_name=self._clean_text(result.rule_name, max_description_chars, stats),
            rule_version=result.rule_version,
            status=result.status,
            severity=result.severity,
            message=self._clean_text(result.message, max_description_chars, stats),
            recommendation=self._clean_text(
                result.recommendation,
                max_description_chars,
                stats,
            ),
            element_ids=result.element_ids,
            relationship_ids=result.relationship_ids,
            findings=(
                tuple(
                    AnalysisFindingContext(
                        subject=finding.subject,
                        subject_id=finding.subject_id,
                        message=self._clean_text(
                            finding.message,
                            max_description_chars,
                            stats,
                        ),
                    )
                    for finding in result.findings
                )
                if include_findings
                else ()
            ),
        )

    def _properties(
        self,
        properties: Mapping[str, str],
        *,
        include_properties: bool,
        max_property_value_chars: int,
        max_properties: int,
        stats: _RedactionStats,
    ) -> tuple[dict[str, str], int]:
        if not include_properties:
            stats.property_values_omitted += len(properties)
            return {}, len(properties)

        cleaned: dict[str, str] = {}
        omitted = 0
        for key in sorted(properties):
            if len(cleaned) >= max_properties:
                omitted += 1
                stats.property_values_omitted += 1
                continue
            value = properties[key]
            if is_sensitive_property_key(key):
                cleaned[key] = _REDACTED
                stats.property_values_redacted += 1
                continue
            redacted, changed = redact_sensitive_text(value)
            if changed:
                stats.text_values_redacted += 1
            truncated, was_truncated = _truncate(redacted, max_property_value_chars)
            if was_truncated:
                stats.property_values_truncated += 1
            cleaned[key] = truncated
        return cleaned, omitted

    def _clean_text(
        self,
        value: str,
        max_chars: int,
        stats: _RedactionStats,
    ) -> str:
        redacted, changed = redact_sensitive_text(value)
        if changed:
            stats.text_values_redacted += 1
        truncated, was_truncated = _truncate(redacted, max_chars)
        if was_truncated:
            stats.text_values_truncated += 1
        return truncated

    def _clean_description(
        self,
        value: str,
        max_chars: int,
        stats: _RedactionStats,
    ) -> tuple[str, bool]:
        redacted, changed = redact_sensitive_text(value)
        if changed:
            stats.text_values_redacted += 1
        truncated, was_truncated = _truncate(redacted, max_chars)
        if was_truncated:
            stats.descriptions_truncated += 1
        return truncated, was_truncated

    def _warnings(
        self,
        *,
        level: str,
        stats: _RedactionStats,
        include_descriptions: bool,
        include_properties: bool,
        include_findings: bool,
    ) -> tuple[str, ...]:
        warnings: list[str] = []
        if level == "compact":
            warnings.append(
                "Descriptions and properties were reduced to fit the maximum context size."
            )
        elif level == "minimal":
            warnings.append(
                "Descriptions, properties and detailed M3 findings were omitted to fit "
                "the maximum context size."
            )
        if not include_descriptions:
            warnings.append("Element and relationship descriptions were omitted.")
        if not include_properties:
            warnings.append("Element and relationship properties were omitted.")
        if not include_findings:
            warnings.append("Detailed M3 findings were omitted.")
        if stats.descriptions_truncated:
            warnings.append(f"{stats.descriptions_truncated} description(s) were truncated.")
        if stats.text_values_truncated:
            warnings.append(f"{stats.text_values_truncated} text value(s) were truncated.")
        if stats.property_values_truncated:
            warnings.append(f"{stats.property_values_truncated} property value(s) were truncated.")
        if stats.property_values_omitted:
            warnings.append(f"{stats.property_values_omitted} property value(s) were omitted.")
        if stats.property_values_redacted:
            warnings.append(
                f"{stats.property_values_redacted} sensitive property value(s) were redacted."
            )
        if stats.text_values_redacted:
            warnings.append(f"{stats.text_values_redacted} text value(s) were redacted.")
        return tuple(warnings)
