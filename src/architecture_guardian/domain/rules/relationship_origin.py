"""Classification of Structurizr relationships for rule scoping."""

from __future__ import annotations

from enum import StrEnum

from architecture_guardian.domain.model import (
    ArchitectureModel,
    ElementType,
    Relationship,
)

_DEPLOYMENT_TYPES = {ElementType.DEPLOYMENT_NODE, ElementType.CONTAINER_INSTANCE}


class RelationshipOrigin(StrEnum):
    """Origin of a relationship in the internal model."""

    EXPLICIT = "EXPLICIT"
    IMPLIED = "IMPLIED"
    DEPLOYMENT = "DEPLOYMENT"
    UNKNOWN = "UNKNOWN"


class RelationshipScope(StrEnum):
    """Relationship categories a rule can target."""

    EXPLICIT = "EXPLICIT"
    IMPLICIT = "IMPLICIT"
    DEPLOYMENT = "DEPLOYMENT"
    ALL = "ALL"


def classify_relationship(
    model: ArchitectureModel,
    relationship: Relationship,
) -> RelationshipOrigin:
    """Classify a relationship without removing it from the model.

    Structurizr marks implied relationships with a ``linkedRelationshipId``.
    Deployment relationships also use this field but connect deployment elements.
    """
    if relationship.linked_relationship_id is None:
        return RelationshipOrigin.EXPLICIT
    try:
        source = model.element(relationship.source_id)
        destination = model.element(relationship.destination_id)
    except KeyError:
        return RelationshipOrigin.UNKNOWN
    if source.type in _DEPLOYMENT_TYPES or destination.type in _DEPLOYMENT_TYPES:
        return RelationshipOrigin.DEPLOYMENT
    return RelationshipOrigin.IMPLIED


def relationships_in_scope(
    model: ArchitectureModel,
    scope: RelationshipScope,
) -> tuple[Relationship, ...]:
    """Return relationships matching the requested scope."""
    if scope is RelationshipScope.ALL:
        return model.relationships
    origin = {
        RelationshipScope.EXPLICIT: RelationshipOrigin.EXPLICIT,
        RelationshipScope.IMPLICIT: RelationshipOrigin.IMPLIED,
        RelationshipScope.DEPLOYMENT: RelationshipOrigin.DEPLOYMENT,
    }[scope]
    return tuple(
        relationship
        for relationship in model.relationships
        if classify_relationship(model, relationship) is origin
    )
