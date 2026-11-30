"""Evaluation summary and consolidated report."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from architecture_guardian.domain.diagnostics import Diagnostic
from architecture_guardian.domain.exceptions import DomainValidationError
from architecture_guardian.domain.model import Workspace
from architecture_guardian.domain.rules.enums import (
    EvaluationStatus,
    GlobalStatus,
    Severity,
)
from architecture_guardian.domain.rules.quality_gate import QualityGateResult
from architecture_guardian.domain.rules.results import RuleResult


@dataclass(frozen=True, slots=True)
class EvaluationSummary:
    """Counts derived from rule results."""

    rules_evaluated: int
    passed: int
    failed: int
    inconclusive: int
    not_applicable: int
    errors: int
    violations_by_severity: Mapping[Severity, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        counts = (
            self.rules_evaluated,
            self.passed,
            self.failed,
            self.inconclusive,
            self.not_applicable,
            self.errors,
        )
        if any(count < 0 for count in counts):
            raise DomainValidationError("Evaluation summary counts must not be negative")
        if self.rules_evaluated != sum(counts[1:]):
            raise DomainValidationError(
                "Evaluation summary total must equal the sum of status counts"
            )
        for severity, count in self.violations_by_severity.items():
            if not isinstance(severity, Severity):
                raise DomainValidationError("Invalid severity in evaluation summary")
            if count < 0:
                raise DomainValidationError("Violation counts must not be negative")

    @classmethod
    def from_results(cls, results: tuple[RuleResult, ...]) -> EvaluationSummary:
        violations = {
            severity: sum(
                1
                for result in results
                if result.status is EvaluationStatus.FAIL and result.severity is severity
            )
            for severity in Severity
        }
        return cls(
            rules_evaluated=len(results),
            passed=sum(1 for result in results if result.status is EvaluationStatus.PASS),
            failed=sum(1 for result in results if result.status is EvaluationStatus.FAIL),
            inconclusive=sum(
                1 for result in results if result.status is EvaluationStatus.INCONCLUSIVE
            ),
            not_applicable=sum(
                1 for result in results if result.status is EvaluationStatus.NOT_APPLICABLE
            ),
            errors=sum(1 for result in results if result.status is EvaluationStatus.ERROR),
            violations_by_severity=violations,
        )


def compute_global_status(results: tuple[RuleResult, ...]) -> GlobalStatus:
    """Derive global conformity independently from the blocking policy."""
    if any(result.status in {EvaluationStatus.FAIL, EvaluationStatus.ERROR} for result in results):
        return GlobalStatus.FAIL
    if any(result.status is EvaluationStatus.INCONCLUSIVE for result in results):
        return GlobalStatus.INCONCLUSIVE
    if any(result.status is EvaluationStatus.PASS for result in results):
        return GlobalStatus.PASS
    return GlobalStatus.NOT_APPLICABLE


@dataclass(frozen=True, slots=True)
class EvaluationReport:
    """Complete deterministic evaluation output."""

    workspace: Workspace
    diagnostics: tuple[Diagnostic, ...]
    results: tuple[RuleResult, ...]
    summary: EvaluationSummary
    quality_gate: QualityGateResult
    global_status: GlobalStatus
    disabled_rule_ids: tuple[str, ...] = ()
    structurizr_version: str | None = None

    def __post_init__(self) -> None:
        if self.summary.rules_evaluated != len(self.results):
            raise DomainValidationError("Evaluation summary must match the number of rule results")
        if len(set(self.disabled_rule_ids)) != len(self.disabled_rule_ids):
            raise DomainValidationError("Disabled rule ids must be unique")
