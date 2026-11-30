"""Rule protocol implemented by concrete evaluators."""

from __future__ import annotations

from typing import Protocol

from architecture_guardian.domain.model import ArchitectureModel
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.results import RuleResult


class Rule(Protocol):
    """A deterministic rule evaluator."""

    @property
    def definition(self) -> RuleDefinition:
        """Rule metadata and normalized parameters."""
        ...

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        """Evaluate the rule against a loaded architecture model."""
        ...
