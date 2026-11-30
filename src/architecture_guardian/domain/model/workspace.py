"""Workspace aggregate root."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from architecture_guardian.domain.exceptions import DomainValidationError
from architecture_guardian.domain.model.architecture import ArchitectureModel


@dataclass(frozen=True, slots=True)
class Workspace:
    """A loaded architecture workspace."""

    id: str | None
    name: str
    description: str
    model: ArchitectureModel
    metadata: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise DomainValidationError("Workspace name must not be empty")
        if self.id is not None and not self.id.strip():
            raise DomainValidationError("Workspace id must not be blank")
        for key, value in self.metadata.items():
            if not key.strip():
                raise DomainValidationError("Workspace metadata keys must not be empty")
            if not isinstance(value, str):
                raise DomainValidationError("Workspace metadata values must be strings")
