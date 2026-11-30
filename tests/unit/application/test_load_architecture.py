"""Unit test for the load-architecture use case."""

from __future__ import annotations

from architecture_guardian.application.dto import LoadedArchitecture, WorkspaceSource
from architecture_guardian.application.use_cases import LoadArchitecture
from architecture_guardian.domain.model import ArchitectureModel, Workspace


class FakeLoader:
    def __init__(self) -> None:
        self.sources: list[WorkspaceSource] = []

    async def load(self, source: WorkspaceSource) -> LoadedArchitecture:
        self.sources.append(source)
        return LoadedArchitecture(
            source=source,
            workspace=Workspace(
                id=None,
                name="Loaded",
                description="",
                model=ArchitectureModel(elements=(), relationships=(), views=()),
            ),
            diagnostics=(),
        )


async def test_use_case_delegates_to_loader() -> None:
    loader = FakeLoader()
    use_case = LoadArchitecture(loader)
    source = WorkspaceSource("workspace.dsl")

    result = await use_case.execute(source)

    assert result.workspace.name == "Loaded"
    assert loader.sources == [source]
