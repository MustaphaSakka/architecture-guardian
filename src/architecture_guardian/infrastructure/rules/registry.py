"""Registry mapping YAML rule types to domain evaluators."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from architecture_guardian.application.exceptions import RuleCatalogError, RuleCatalogErrorCode
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.rule import Rule


@dataclass(frozen=True, slots=True)
class RuleSpec:
    """Parameter schema and evaluator factory for one rule type."""

    params_model: type[BaseModel]
    factory: Callable[[RuleDefinition], Rule]


class RuleRegistry:
    """Explicit registry; the orchestration engine never changes when a type is added."""

    def __init__(self) -> None:
        self._specs: dict[str, RuleSpec] = {}

    def register(
        self,
        rule_type: str,
        params_model: type[BaseModel],
        factory: Callable[[RuleDefinition], Rule],
    ) -> None:
        if not rule_type.strip():
            raise ValueError("rule_type must not be empty")
        if rule_type in self._specs:
            raise ValueError(f"Rule type '{rule_type}' is already registered")
        self._specs[rule_type] = RuleSpec(params_model=params_model, factory=factory)

    def normalize_parameters(
        self,
        rule_type: str,
        raw: Mapping[str, Any],
        *,
        rule_id: str | None = None,
    ) -> dict[str, Any]:
        spec = self._specs.get(rule_type)
        if spec is None:
            raise RuleCatalogError(
                RuleCatalogErrorCode.UNKNOWN_RULE_TYPE,
                f"Unknown rule_type '{rule_type}'.",
            )
        try:
            validated = spec.params_model.model_validate(dict(raw))
        except ValidationError as exc:
            label = rule_id or rule_type
            raise RuleCatalogError(
                RuleCatalogErrorCode.INVALID_RULE_PARAMETERS,
                f"Invalid parameters for rule {label}.",
            ) from exc
        return validated.model_dump(mode="json")

    def build(self, definition: RuleDefinition) -> Rule:
        spec = self._specs.get(definition.rule_type)
        if spec is None:
            raise RuleCatalogError(
                RuleCatalogErrorCode.UNKNOWN_RULE_TYPE,
                f"Unknown rule_type '{definition.rule_type}'.",
            )
        return spec.factory(definition)

    @property
    def rule_types(self) -> tuple[str, ...]:
        return tuple(sorted(self._specs))
