"""Quality gate policy and result."""

from __future__ import annotations

from dataclasses import dataclass, field

from architecture_guardian.domain.exceptions import DomainValidationError
from architecture_guardian.domain.rules.enums import GateStatus, Severity


@dataclass(frozen=True, slots=True)
class QualityGatePolicy:
    """Configurable blocking policy.

    Technical ERROR results always block, independently of this policy.
    """

    blocking_severities: frozenset[Severity] = field(
        default_factory=lambda: frozenset({Severity.CRITICAL})
    )
    fail_on_inconclusive: bool = False


@dataclass(frozen=True, slots=True)
class QualityGateResult:
    """Decision produced by the quality gate."""

    status: GateStatus
    blocking_severities: frozenset[Severity]
    blocking_rule_ids: tuple[str, ...]
    fail_on_inconclusive: bool
    reason: str

    def __post_init__(self) -> None:
        if not self.reason.strip():
            raise DomainValidationError("Quality gate reason must not be empty")
        if len(set(self.blocking_rule_ids)) != len(self.blocking_rule_ids):
            raise DomainValidationError("Quality gate blocking rule ids must be unique")

    @property
    def passed(self) -> bool:
        return self.status is GateStatus.PASS
