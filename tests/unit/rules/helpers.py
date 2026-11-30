"""Helpers for deterministic rule tests."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from architecture_guardian.domain.model import (
    ArchitectureModel,
    Element,
    ElementType,
    Relationship,
    View,
    ViewType,
)
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.enums import RuleCategory, Severity
from architecture_guardian.infrastructure.structurizr.mapper import JsonWorkspaceMapper

_FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "structurizr"


def map_fixture(name: str) -> ArchitectureModel:
    return (
        JsonWorkspaceMapper()
        .map_json_text((_FIXTURES / name).read_text(encoding="utf-8"))
        .workspace.model
    )


def definition(
    rule_type: str,
    parameters: dict[str, object],
    *,
    rule_id: str = "TST-001",
    severity: Severity = Severity.MEDIUM,
    enabled: bool = True,
) -> RuleDefinition:
    return RuleDefinition(
        id=rule_id,
        name="Test rule",
        description="Test rule description",
        version="1.0.0",
        owner="test-owner",
        created_at=date(2026, 11, 29),
        updated_at=date(2026, 11, 30),
        standard="Test standard",
        category=RuleCategory.ARCHITECTURE,
        rule_type=rule_type,
        severity=severity,
        enabled=enabled,
        parameters=parameters,
        recommendation="Apply the test recommendation.",
    )


def element(
    element_id: str,
    element_type: ElementType,
    name: str,
    *,
    description: str = "Element description",
    technology: str = "",
    tags: tuple[str, ...] = (),
    properties: dict[str, str] | None = None,
    parent_id: str | None = None,
    architecture_id: str | None = None,
    instance_of_id: str | None = None,
    environment: str | None = None,
) -> Element:
    return Element(
        id=element_id,
        structurizr_id=element_id,
        type=element_type,
        name=name,
        description=description,
        technology=technology,
        tags=frozenset(tags),
        properties=properties or {},
        parent_id=parent_id,
        architecture_id=architecture_id,
        instance_of_id=instance_of_id,
        environment=environment,
    )


def relationship(
    relationship_id: str,
    source_id: str,
    destination_id: str,
    *,
    description: str = "Relationship description",
    technology: str = "HTTPS",
    properties: dict[str, str] | None = None,
    tags: tuple[str, ...] = (),
    architecture_id: str | None = None,
    linked_relationship_id: str | None = None,
) -> Relationship:
    return Relationship(
        id=relationship_id,
        structurizr_id=relationship_id,
        source_id=source_id,
        destination_id=destination_id,
        description=description,
        technology=technology,
        tags=frozenset(tags),
        properties=properties or {},
        architecture_id=architecture_id,
        linked_relationship_id=linked_relationship_id,
    )


def view(
    key: str,
    view_type: ViewType,
    *,
    name: str | None = None,
    element_ids: tuple[str, ...] = (),
    relationship_ids: tuple[str, ...] = (),
) -> View:
    return View(
        key=key,
        name=name or key,
        type=view_type,
        element_ids=element_ids,
        relationship_ids=relationship_ids,
    )


def model(
    elements: tuple[Element, ...],
    relationships: tuple[Relationship, ...] = (),
    views: tuple[View, ...] = (),
) -> ArchitectureModel:
    return ArchitectureModel(
        elements=elements,
        relationships=relationships,
        views=views,
    )
