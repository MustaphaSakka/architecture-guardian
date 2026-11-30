"""Safe, bounded context sent to an architecture analysis provider.

The context is deliberately typed and contains only redacted, truncated data.
It never contains filesystem paths, environment variables, secrets or raw
Structurizr payloads.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from architecture_guardian.domain.exceptions import DomainValidationError
from architecture_guardian.domain.model import ElementType
from architecture_guardian.domain.rules.enums import (
    EvaluationStatus,
    FindingSubject,
    Severity,
)
from architecture_guardian.domain.rules.relationship_origin import RelationshipOrigin


def _require_text(value: str, field_name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise DomainValidationError(f"{field_name} must not be empty")


def _validate_string_map(values: Mapping[str, str], field_name: str) -> None:
    for key, value in values.items():
        if not isinstance(key, str) or not key.strip():
            raise DomainValidationError(f"{field_name} keys must not be empty")
        if not isinstance(value, str):
            raise DomainValidationError(f"{field_name} values must be strings")


def _validate_unique(values: tuple[str, ...], field_name: str) -> None:
    if len(set(values)) != len(values):
        raise DomainValidationError(f"{field_name} must be unique")
    for value in values:
        _require_text(value, field_name)


@dataclass(frozen=True, slots=True)
class AnalysisFindingContext:
    """A deterministic finding reduced to the fields useful for qualitative analysis."""

    subject: FindingSubject
    subject_id: str | None
    message: str

    def __post_init__(self) -> None:
        _require_text(self.message, "Analysis finding message")
        if self.subject in {FindingSubject.ELEMENT, FindingSubject.RELATIONSHIP} and (
            self.subject_id is None or not self.subject_id.strip()
        ):
            raise DomainValidationError(
                "Element and relationship analysis findings require a subject id"
            )


@dataclass(frozen=True, slots=True)
class AnalysisRuleContext:
    """One deterministic M3 rule result exposed to the AI as authoritative context."""

    rule_id: str
    rule_name: str
    rule_version: str
    status: EvaluationStatus
    severity: Severity
    message: str
    recommendation: str
    element_ids: tuple[str, ...] = ()
    relationship_ids: tuple[str, ...] = ()
    findings: tuple[AnalysisFindingContext, ...] = ()

    def __post_init__(self) -> None:
        for field_name in ("rule_id", "rule_name", "rule_version", "message", "recommendation"):
            _require_text(str(getattr(self, field_name)), f"Analysis rule {field_name}")
        _validate_unique(self.element_ids, "Analysis rule element ids")
        _validate_unique(self.relationship_ids, "Analysis rule relationship ids")


@dataclass(frozen=True, slots=True)
class AnalysisElementContext:
    """A redacted, bounded C4 element representation."""

    id: str
    name: str
    type: ElementType
    description: str = ""
    technology: str = ""
    tags: tuple[str, ...] = ()
    properties: Mapping[str, str] = field(default_factory=dict)
    parent_id: str | None = None
    architecture_id: str | None = None
    instance_of_id: str | None = None
    environment: str | None = None
    description_truncated: bool = False
    properties_omitted: int = 0

    def __post_init__(self) -> None:
        _require_text(self.id, "Analysis element id")
        _require_text(self.name, "Analysis element name")
        if self.architecture_id is not None:
            _require_text(self.architecture_id, "Analysis element architecture_id")
        if self.instance_of_id is not None:
            _require_text(self.instance_of_id, "Analysis element instance_of_id")
        if self.environment is not None:
            _require_text(self.environment, "Analysis element environment")
        _validate_unique(self.tags, "Analysis element tags")
        _validate_string_map(self.properties, "Analysis element properties")
        if self.properties_omitted < 0:
            raise DomainValidationError("Omitted properties must not be negative")


@dataclass(frozen=True, slots=True)
class AnalysisRelationshipContext:
    """A redacted, bounded C4 relationship representation with its origin."""

    id: str
    source_id: str
    destination_id: str
    description: str = ""
    technology: str = ""
    tags: tuple[str, ...] = ()
    properties: Mapping[str, str] = field(default_factory=dict)
    origin: RelationshipOrigin = RelationshipOrigin.EXPLICIT
    evaluated_by_default_rules: bool = True
    architecture_id: str | None = None
    description_truncated: bool = False
    properties_omitted: int = 0

    def __post_init__(self) -> None:
        _require_text(self.id, "Analysis relationship id")
        _require_text(self.source_id, "Analysis relationship source_id")
        _require_text(self.destination_id, "Analysis relationship destination_id")
        if self.architecture_id is not None:
            _require_text(self.architecture_id, "Analysis relationship architecture_id")
        _validate_unique(self.tags, "Analysis relationship tags")
        _validate_string_map(self.properties, "Analysis relationship properties")
        if self.properties_omitted < 0:
            raise DomainValidationError("Omitted properties must not be negative")


@dataclass(frozen=True, slots=True)
class ArchitectureAnalysisRequest:
    """Bounded and redacted input for one stateless analysis call."""

    workspace_id: str | None
    workspace_name: str
    workspace_description: str
    elements: tuple[AnalysisElementContext, ...]
    relationships: tuple[AnalysisRelationshipContext, ...]
    rule_results: tuple[AnalysisRuleContext, ...]
    context_characters: int
    context_truncated: bool = False
    omitted_element_ids: tuple[str, ...] = ()
    omitted_relationship_ids: tuple[str, ...] = ()
    omitted_rule_ids: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.workspace_id is not None:
            _require_text(self.workspace_id, "Analysis workspace id")
        _require_text(self.workspace_name, "Analysis workspace name")
        if not self.elements:
            raise DomainValidationError("An analysis request must contain at least one element")
        if self.context_characters < 0:
            raise DomainValidationError("Analysis context characters must not be negative")

        element_ids = tuple(element.id for element in self.elements)
        relationship_ids = tuple(relationship.id for relationship in self.relationships)
        rule_ids = tuple(result.rule_id for result in self.rule_results)
        _validate_unique(element_ids, "Analysis element ids")
        _validate_unique(relationship_ids, "Analysis relationship ids")
        _validate_unique(rule_ids, "Analysis rule ids")
        _validate_unique(self.omitted_element_ids, "Omitted element ids")
        _validate_unique(self.omitted_relationship_ids, "Omitted relationship ids")
        _validate_unique(self.omitted_rule_ids, "Omitted rule ids")
        for warning in self.warnings:
            _require_text(warning, "Analysis context warning")

        known_elements = set(element_ids)
        for relationship in self.relationships:
            if relationship.source_id not in known_elements:
                raise DomainValidationError(
                    f"Analysis relationship {relationship.id} references unknown source "
                    f"{relationship.source_id}"
                )
            if relationship.destination_id not in known_elements:
                raise DomainValidationError(
                    f"Analysis relationship {relationship.id} references unknown destination "
                    f"{relationship.destination_id}"
                )

        if known_elements.intersection(self.omitted_element_ids):
            raise DomainValidationError("Omitted element ids must not be present in the context")
        if set(relationship_ids).intersection(self.omitted_relationship_ids):
            raise DomainValidationError(
                "Omitted relationship ids must not be present in the context"
            )
        if set(rule_ids).intersection(self.omitted_rule_ids):
            raise DomainValidationError("Omitted rule ids must not be present in the context")
