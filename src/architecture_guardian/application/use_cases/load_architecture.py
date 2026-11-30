"""Use case: load a Structurizr workspace into the internal C4 model."""

from __future__ import annotations

from architecture_guardian.application.dto import LoadedArchitecture, WorkspaceSource
from architecture_guardian.application.ports import ArchitectureLoader


class LoadArchitecture:
    """Delegate workspace loading to the configured architecture loader."""

    def __init__(self, loader: ArchitectureLoader) -> None:
        self._loader = loader

    async def execute(self, source: WorkspaceSource) -> LoadedArchitecture:
        """Load a workspace from a logical path."""
        return await self._loader.load(source)
