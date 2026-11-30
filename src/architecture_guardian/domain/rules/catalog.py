"""Rule catalog aggregate."""

from __future__ import annotations

from dataclasses import dataclass

from architecture_guardian.domain.exceptions import DomainValidationError
from architecture_guardian.domain.rules.quality_gate import QualityGatePolicy
from architecture_guardian.domain.rules.rule import Rule


@dataclass(frozen=True, slots=True)
class RuleCatalog:
    """Loaded rules and their quality gate policy."""

    rules: tuple[Rule, ...]
    quality_gate: QualityGatePolicy

    def __post_init__(self) -> None:
        if not self.rules:
            raise DomainValidationError("Rule catalog must contain at least one rule")
        ids = [rule.definition.id for rule in self.rules]
        if len(set(ids)) != len(ids):
            raise DomainValidationError("Rule ids must be unique in a catalog")
