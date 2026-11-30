"""Typed accessors for rule parameters.

The YAML adapter validates parameters with Pydantic before constructing rules.
These helpers keep the domain independent from Pydantic while providing clear
errors if an evaluator is constructed manually with invalid parameters.
"""

from __future__ import annotations

from collections.abc import Mapping

from architecture_guardian.domain.model import ElementType, ViewType
from architecture_guardian.domain.rules.exceptions import RuleEvaluationConfigurationError
from architecture_guardian.domain.rules.relationship_origin import RelationshipScope


def string_value(
    parameters: Mapping[str, object],
    key: str,
    *,
    default: str | None = None,
) -> str:
    value = parameters.get(key, default)
    if not isinstance(value, str) or not value.strip():
        raise RuleEvaluationConfigurationError(f"Parameter '{key}' must be a non-empty string")
    return value


def string_tuple(
    parameters: Mapping[str, object],
    key: str,
    *,
    default: tuple[str, ...] = (),
) -> tuple[str, ...]:
    value = parameters.get(key, default)
    if not isinstance(value, (list, tuple)):
        raise RuleEvaluationConfigurationError(f"Parameter '{key}' must be a list of strings")
    result: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise RuleEvaluationConfigurationError(
                f"Parameter '{key}' must contain non-empty strings"
            )
        result.append(item)
    return tuple(result)


def bool_value(
    parameters: Mapping[str, object],
    key: str,
    *,
    default: bool,
) -> bool:
    value = parameters.get(key, default)
    if not isinstance(value, bool):
        raise RuleEvaluationConfigurationError(f"Parameter '{key}' must be a boolean")
    return value


def element_type_tuple(
    parameters: Mapping[str, object],
    key: str,
    *,
    default: tuple[ElementType, ...] = (),
) -> tuple[ElementType, ...]:
    raw_values = parameters.get(key, default)
    if not isinstance(raw_values, (list, tuple)):
        raise RuleEvaluationConfigurationError(f"Parameter '{key}' must be a list")
    result: list[ElementType] = []
    for value in raw_values:
        try:
            result.append(ElementType(value))
        except ValueError as exc:
            raise RuleEvaluationConfigurationError(
                f"Unknown element type in parameter '{key}': {value}"
            ) from exc
    return tuple(result)


def view_type_tuple(
    parameters: Mapping[str, object],
    key: str,
    *,
    default: tuple[ViewType, ...] = (),
) -> tuple[ViewType, ...]:
    raw_values = parameters.get(key, default)
    if not isinstance(raw_values, (list, tuple)):
        raise RuleEvaluationConfigurationError(f"Parameter '{key}' must be a list")
    result: list[ViewType] = []
    for value in raw_values:
        try:
            result.append(ViewType(value))
        except ValueError as exc:
            raise RuleEvaluationConfigurationError(
                f"Unknown view type in parameter '{key}': {value}"
            ) from exc
    return tuple(result)


def relationship_scope(
    parameters: Mapping[str, object],
    key: str = "relationship_scope",
    *,
    default: RelationshipScope = RelationshipScope.EXPLICIT,
) -> RelationshipScope:
    value = parameters.get(key, default)
    if not isinstance(value, str):
        raise RuleEvaluationConfigurationError(f"Parameter '{key}' must be a relationship scope")
    try:
        return RelationshipScope(value)
    except ValueError as exc:
        raise RuleEvaluationConfigurationError(
            f"Unknown relationship scope in parameter '{key}': {value}"
        ) from exc


def mapping_tuple(
    parameters: Mapping[str, object],
    key: str,
) -> tuple[Mapping[str, object], ...]:
    value = parameters.get(key)
    if not isinstance(value, (list, tuple)):
        raise RuleEvaluationConfigurationError(f"Parameter '{key}' must be a list")
    result: list[Mapping[str, object]] = []
    for item in value:
        if not isinstance(item, Mapping):
            raise RuleEvaluationConfigurationError(f"Parameter '{key}' must contain objects")
        result.append(item)
    return tuple(result)
