"""C4 view metadata retained for traceability."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from architecture_guardian.domain.exceptions import DomainValidationError


class ViewType(StrEnum):
    """Supported C4 view types."""

    SYSTEM_CONTEXT = "SYSTEM_CONTEXT"
    CONTAINER = "CONTAINER"
    COMPONENT = "COMPONENT"
    DEPLOYMENT = "DEPLOYMENT"


@dataclass(frozen=True, slots=True)
class View:
    """A retained view, referencing elements and relationships by internal id."""

    key: str
    name: str
    type: ViewType
    element_ids: tuple[str, ...] = ()
    relationship_ids: tuple[str, ...] = ()
    software_system_id: str | None = None
    container_id: str | None = None
    environment: str | None = None

    def __post_init__(self) -> None:
        if not self.key.strip():
            raise DomainValidationError("View key must not be empty")
        if not self.name.strip():
            raise DomainValidationError("View name must not be empty")
        if len(set(self.element_ids)) != len(self.element_ids):
            raise DomainValidationError("View element ids must be unique")
        if len(set(self.relationship_ids)) != len(self.relationship_ids):
            raise DomainValidationError("View relationship ids must be unique")
        for element_id in self.element_ids:
            if not element_id.strip():
                raise DomainValidationError("View element ids must not be empty")
        for relationship_id in self.relationship_ids:
            if not relationship_id.strip():
                raise DomainValidationError("View relationship ids must not be empty")
