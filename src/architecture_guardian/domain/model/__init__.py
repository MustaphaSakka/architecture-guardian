"""Framework-independent C4 architecture model."""

from architecture_guardian.domain.model.architecture import ArchitectureModel
from architecture_guardian.domain.model.element import Element, ElementType
from architecture_guardian.domain.model.relationship import Relationship
from architecture_guardian.domain.model.view import View, ViewType
from architecture_guardian.domain.model.workspace import Workspace

__all__ = [
    "ArchitectureModel",
    "Element",
    "ElementType",
    "Relationship",
    "View",
    "ViewType",
    "Workspace",
]
