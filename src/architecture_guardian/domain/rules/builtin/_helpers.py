"""Shared helpers for built-in rule evaluators."""

from __future__ import annotations

import re
from collections.abc import Mapping

from architecture_guardian.domain.model import (
    ArchitectureModel,
    Element,
    ElementType,
    Relationship,
)
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.enums import (
    EvaluationStatus,
    FindingSubject,
)
from architecture_guardian.domain.rules.exceptions import RuleEvaluationConfigurationError
from architecture_guardian.domain.rules.relationship_origin import (
    RelationshipOrigin,
    RelationshipScope,
)
from architecture_guardian.domain.rules.relationship_origin import (
    relationships_in_scope as scoped_relationships,
)
from architecture_guardian.domain.rules.results import Finding, RuleResult

LOGICAL_ELEMENT_TYPES = (
    ElementType.PERSON,
    ElementType.SOFTWARE_SYSTEM,
    ElementType.CONTAINER,
    ElementType.COMPONENT,
)

_TOKEN_SEPARATOR = re.compile(r"[/\s;,]+")


def build_result(
    definition: RuleDefinition,
    status: EvaluationStatus,
    message: str,
    *,
    findings: tuple[Finding, ...] = (),
    context: Mapping[str, object] | None = None,
) -> RuleResult:
    return RuleResult(
        rule_id=definition.id,
        rule_name=definition.name,
        rule_version=definition.version,
        status=status,
        severity=definition.severity,
        message=message,
        description=definition.description,
        recommendation=definition.recommendation,
        findings=findings,
        context=_context_from_mapping(context or {}),
    )


def _context(**values: object) -> dict[str, str]:
    return {key: str(value) for key, value in values.items()}


def _context_from_mapping(values: Mapping[str, object]) -> dict[str, str]:
    return {key: str(value) for key, value in values.items()}


def element_finding(
    element_id: str,
    message: str,
    **context: object,
) -> Finding:
    return Finding(
        subject=FindingSubject.ELEMENT,
        subject_id=element_id,
        message=message,
        context=_context(**context),
    )


def relationship_finding(
    relationship_id: str,
    message: str,
    **context: object,
) -> Finding:
    return Finding(
        subject=FindingSubject.RELATIONSHIP,
        subject_id=relationship_id,
        message=message,
        context=_context(**context),
    )


def architecture_finding(message: str, **context: object) -> Finding:
    return Finding(
        subject=FindingSubject.ARCHITECTURE,
        subject_id=None,
        message=message,
        context=_context(**context),
    )


def element_tags(element: Element) -> frozenset[str]:
    return frozenset(tag.casefold() for tag in element.tags)


def elements_with_tags(model: ArchitectureModel, tags: tuple[str, ...]) -> tuple[Element, ...]:
    normalized = {tag.casefold() for tag in tags}
    return tuple(
        element
        for element in model.elements
        if element.type in LOGICAL_ELEMENT_TYPES and element_tags(element) & normalized
    )


def elements_of_types(
    model: ArchitectureModel,
    element_types: tuple[ElementType, ...],
) -> tuple[Element, ...]:
    return tuple(element for element in model.elements if element.type in element_types)


def relationships_in_scope(
    model: ArchitectureModel,
    scope: RelationshipScope,
) -> tuple[Relationship, ...]:
    return scoped_relationships(model, scope)


def normalize_token(value: str) -> str:
    first = _TOKEN_SEPARATOR.split(value.strip().upper(), maxsplit=1)[0]
    return first.strip()


def technology_matches(value: str, allowed: tuple[str, ...]) -> bool:
    normalized = " ".join(value.casefold().split())
    for candidate in allowed:
        candidate_normalized = " ".join(candidate.casefold().split())
        if normalized == candidate_normalized or normalized.startswith(f"{candidate_normalized} "):
            return True
    return False


def selector_matches(
    element: Element,
    tags: tuple[str, ...],
    names: tuple[str, ...],
) -> bool:
    tag_match = bool(tags and element_tags(element) & {tag.casefold() for tag in tags})
    name_match = bool(names and element.name.casefold() in {name.casefold() for name in names})
    return tag_match or name_match


def selector_from_mapping(value: object) -> tuple[tuple[str, ...], tuple[str, ...]]:
    if not isinstance(value, Mapping):
        raise RuleEvaluationConfigurationError("Dependency selector must be an object")
    raw_tags = value.get("tags", [])
    raw_names = value.get("names", [])
    if not isinstance(raw_tags, (list, tuple)) or not isinstance(raw_names, (list, tuple)):
        raise RuleEvaluationConfigurationError("Dependency selector tags and names must be lists")
    tags = tuple(str(tag) for tag in raw_tags if str(tag).strip())
    names = tuple(str(name) for name in raw_names if str(name).strip())
    if not tags and not names:
        raise RuleEvaluationConfigurationError("Dependency selector must define tags or names")
    return tags, names


def origin_context(origin: RelationshipOrigin) -> dict[str, str]:
    return {"relationship_origin": origin.value}
