"""Domain exceptions for rule configuration and evaluation."""

from __future__ import annotations

from architecture_guardian.domain.exceptions import DomainError


class RuleConfigurationError(DomainError):
    """A rule definition or its parameters are invalid."""


class RuleEvaluationConfigurationError(RuleConfigurationError):
    """A rule evaluator could not read its configured parameters."""
