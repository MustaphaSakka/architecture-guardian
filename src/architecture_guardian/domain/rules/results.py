"""Structured rule results and findings."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

from architecture_guardian.domain.exceptions import DomainValidationError
from architecture_guardian.domain.rules.enums import (
    EvaluationStatus,
    FindingSubject,
    Severity,
)


@dataclass(frozen=True, slots=True)
class Finding:
    """A precise observation attached to a rule result."""

    subject: FindingSubject
    subject_id: str | None
    message: str
    context: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.message.strip():
            raise DomainValidationError("Finding message must not be empty")
        if self.subject in {FindingSubject.ELEMENT, FindingSubject.RELATIONSHIP} and (
            self.subject_id is None or not self.subject_id.strip()
        ):
            raise DomainValidationError("Element and relationship findings require a subject id")
        for key, value in self.context.items():
            if not isinstance(key, str) or not key.strip():
                raise DomainValidationError("Finding context keys must not be empty")
            if not isinstance(value, str):
                raise DomainValidationError("Finding context values must be strings")


@dataclass(frozen=True, slots=True)
class RuleResult:
    """Aggregated result of one rule evaluation."""

    rule_id: str
    rule_name: str
    rule_version: str
    status: EvaluationStatus
    severity: Severity
    message: str
    description: str
    recommendation: str
    findings: tuple[Finding, ...] = ()
    context: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for field_name in (
            "rule_id",
            "rule_name",
            "rule_version",
            "message",
            "description",
            "recommendation",
        ):
            if not str(getattr(self, field_name)).strip():
                raise DomainValidationError(f"Rule result {field_name} must not be empty")
        for key, value in self.context.items():
            if not isinstance(key, str) or not key.strip():
                raise DomainValidationError("Rule result context keys must not be empty")
            if not isinstance(value, str):
                raise DomainValidationError("Rule result context values must be strings")

    @property
    def element_ids(self) -> tuple[str, ...]:
        """Element ids referenced by findings, deduplicated in order."""
        return _unique(
            finding.subject_id
            for finding in self.findings
            if finding.subject is FindingSubject.ELEMENT and finding.subject_id
        )

    @property
    def relationship_ids(self) -> tuple[str, ...]:
        """Relationship ids referenced by findings, deduplicated in order."""
        return _unique(
            finding.subject_id
            for finding in self.findings
            if finding.subject is FindingSubject.RELATIONSHIP and finding.subject_id
        )


def _unique(values: Iterable[str]) -> tuple[str, ...]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return tuple(result)
