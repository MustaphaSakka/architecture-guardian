"""C4 relationship model."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from architecture_guardian.domain.exceptions import DomainValidationError


@dataclass(frozen=True, slots=True)
class Relationship:
    """A directed relationship between two architecture elements."""

    id: str
    structurizr_id: str
    source_id: str
    destination_id: str
    description: str = ""
    technology: str = ""
    tags: frozenset[str] = field(default_factory=frozenset)
    properties: Mapping[str, str] = field(default_factory=dict)
    architecture_id: str | None = None
    linked_relationship_id: str | None = None

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise DomainValidationError("Relationship id must not be empty")
        if not self.structurizr_id.strip():
            raise DomainValidationError("Relationship structurizr_id must not be empty")
        if not self.source_id.strip():
            raise DomainValidationError("Relationship source_id must not be empty")
        if not self.destination_id.strip():
            raise DomainValidationError("Relationship destination_id must not be empty")
        if self.architecture_id is not None and not self.architecture_id.strip():
            raise DomainValidationError("Relationship architecture_id must not be blank")
        for key, value in self.properties.items():
            if not key.strip():
                raise DomainValidationError("Relationship property keys must not be empty")
            if not isinstance(value, str):
                raise DomainValidationError("Relationship property values must be strings")
