"""Enumerations shared by the deterministic rule engine."""

from __future__ import annotations

from enum import StrEnum


class Severity(StrEnum):
    """Rule severity, independent from evaluation status."""

    INFO = "INFO"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

    @property
    def rank(self) -> int:
        return _SEVERITY_RANK[self]


_SEVERITY_RANK = {
    Severity.INFO: 0,
    Severity.LOW: 1,
    Severity.MEDIUM: 2,
    Severity.HIGH: 3,
    Severity.CRITICAL: 4,
}


class EvaluationStatus(StrEnum):
    """Normalized result of a rule evaluation."""

    PASS = "PASS"
    FAIL = "FAIL"
    INCONCLUSIVE = "INCONCLUSIVE"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    ERROR = "ERROR"


class RuleCategory(StrEnum):
    """Rule category used by the catalog."""

    ARCHITECTURE = "architecture"
    DOCUMENTATION = "documentation"
    SECURITY = "security"
    TECHNOLOGY = "technology"
    COMMUNICATION = "communication"
    DEPENDENCIES = "dependencies"


class FindingSubject(StrEnum):
    """Subject type referenced by a finding."""

    ELEMENT = "ELEMENT"
    RELATIONSHIP = "RELATIONSHIP"
    ARCHITECTURE = "ARCHITECTURE"
    RULE = "RULE"


class GlobalStatus(StrEnum):
    """Global conformity status derived from all rule results."""

    PASS = "PASS"
    FAIL = "FAIL"
    INCONCLUSIVE = "INCONCLUSIVE"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class GateStatus(StrEnum):
    """Quality gate decision."""

    PASS = "PASS"
    FAIL = "FAIL"
