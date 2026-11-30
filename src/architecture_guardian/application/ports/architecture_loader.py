"""Port for loading a Structurizr workspace into the internal C4 model."""

from __future__ import annotations

from typing import Protocol

from architecture_guardian.application.dto import LoadedArchitecture, WorkspaceSource


class ArchitectureLoader(Protocol):
    """Load, validate, export and map a workspace."""

    async def load(self, source: WorkspaceSource) -> LoadedArchitecture:
        """Load a workspace from a logical path."""
        ...
