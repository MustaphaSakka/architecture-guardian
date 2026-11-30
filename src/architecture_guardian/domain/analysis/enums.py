"""Enumerations for optional qualitative architecture analysis."""

from __future__ import annotations

from enum import StrEnum


class AnalysisStatus(StrEnum):
    """Lifecycle status of one AI analysis attempt."""

    COMPLETED = "COMPLETED"
    SKIPPED = "SKIPPED"
    FAILED = "FAILED"
    REFUSED = "REFUSED"


class AnalysisSource(StrEnum):
    """Origin of an observation, risk or recommendation."""

    MODEL_OBSERVATION = "MODEL_OBSERVATION"
    M3_RULE_RESULT = "M3_RULE_RESULT"
    AI_INFERENCE = "AI_INFERENCE"


class RiskSeverity(StrEnum):
    """Qualitative risk severity, independent from deterministic rule severity."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class OverallAssessment(StrEnum):
    """Advisory overall assessment produced by the AI.

    This assessment never replaces the deterministic global status or the
    quality gate. It is displayed separately.
    """

    SOUND = "SOUND"
    CONCERNS = "CONCERNS"
    SIGNIFICANT_RISKS = "SIGNIFICANT_RISKS"
    CRITICAL_RISKS = "CRITICAL_RISKS"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class AnalysisErrorCode(StrEnum):
    """Stable error codes for the optional AI analysis."""

    AI_DISABLED = "AI_DISABLED"
    AI_NOT_CONFIGURED = "AI_NOT_CONFIGURED"
    AI_INSUFFICIENT_CONTEXT = "AI_INSUFFICIENT_CONTEXT"
    AI_CONTEXT_TOO_LARGE = "AI_CONTEXT_TOO_LARGE"
    AI_TIMEOUT = "AI_TIMEOUT"
    AI_AUTHENTICATION_FAILED = "AI_AUTHENTICATION_FAILED"
    AI_RATE_LIMITED = "AI_RATE_LIMITED"
    AI_PROVIDER_UNAVAILABLE = "AI_PROVIDER_UNAVAILABLE"
    AI_INVALID_RESPONSE = "AI_INVALID_RESPONSE"
    AI_REFUSED = "AI_REFUSED"
    AI_UNEXPECTED_ERROR = "AI_UNEXPECTED_ERROR"
