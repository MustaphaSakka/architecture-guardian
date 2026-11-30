"""C4 element model, independent from Structurizr."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum

from architecture_guardian.domain.exceptions import DomainValidationError


class ElementType(StrEnum):
    """Supported C4 and deployment element types."""

    PERSON = "PERSON"
    SOFTWARE_SYSTEM = "SOFTWARE_SYSTEM"
    CONTAINER = "CONTAINER"
    COMPONENT = "COMPONENT"
    DEPLOYMENT_NODE = "DEPLOYMENT_NODE"
    CONTAINER_INSTANCE = "CONTAINER_INSTANCE"


@dataclass(frozen=True, slots=True)
class Element:
    """An architecture element.

    ``id`` is the internal identifier used by relationships and views. In M2 it is
    intentionally equal to ``structurizr_id``; the stable comparison identifier is
    the optional ``architecture_id`` property.
    """

    id: str
    structurizr_id: str
    type: ElementType
    name: str
    description: str = ""
    technology: str = ""
    tags: frozenset[str] = field(default_factory=frozenset)
    properties: Mapping[str, str] = field(default_factory=dict)
    parent_id: str | None = None
    architecture_id: str | None = None
    instance_of_id: str | None = None
    environment: str | None = None
    location: str | None = None
    instances: int | None = None
    instance_id: int | None = None

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise DomainValidationError("Element id must not be empty")
        if not self.structurizr_id.strip():
            raise DomainValidationError("Element structurizr_id must not be empty")
        if not self.name.strip():
            raise DomainValidationError("Element name must not be empty")
        if self.architecture_id is not None and not self.architecture_id.strip():
            raise DomainValidationError("Element architecture_id must not be blank")
        if self.type is ElementType.CONTAINER and self.parent_id is None:
            raise DomainValidationError("Container must have a parent software system")
        if self.type is ElementType.COMPONENT and self.parent_id is None:
            raise DomainValidationError("Component must have a parent container")
        if self.type is ElementType.CONTAINER_INSTANCE:
            if self.parent_id is None:
                raise DomainValidationError("Container instance must have a parent deployment node")
            if self.instance_of_id is None:
                raise DomainValidationError("Container instance must reference a container")
            if not self.environment:
                raise DomainValidationError("Container instance must have an environment")
        if self.type is ElementType.DEPLOYMENT_NODE and not self.environment:
            raise DomainValidationError("Deployment node must have an environment")
        if self.instances is not None and self.instances < 0:
            raise DomainValidationError("Element instances must not be negative")
        if self.instance_id is not None and self.instance_id < 0:
            raise DomainValidationError("Element instance_id must not be negative")
        for key, value in self.properties.items():
            if not key.strip():
                raise DomainValidationError("Element property keys must not be empty")
            if not isinstance(value, str):
                raise DomainValidationError("Element property values must be strings")
