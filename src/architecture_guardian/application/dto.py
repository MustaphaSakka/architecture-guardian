"""Application DTOs shared with interface adapters."""

from __future__ import annotations

from dataclasses import dataclass

from architecture_guardian.domain.diagnostics import Diagnostic
from architecture_guardian.domain.model import Workspace


@dataclass(frozen=True, slots=True)
class ApplicationInfo:
    """Identity of the running application, exposed by the health endpoint."""

    name: str
    version: str
    environment: str


@dataclass(frozen=True, slots=True)
class WorkspaceSource:
    """A logical path to a Structurizr DSL workspace."""

    path: str


@dataclass(frozen=True, slots=True)
class MappingResult:
    """Result of mapping an external workspace payload to the domain model."""

    workspace: Workspace
    diagnostics: tuple[Diagnostic, ...]


@dataclass(frozen=True, slots=True)
class LoadedArchitecture:
    """A loaded workspace plus its mapping diagnostics and tool provenance."""

    source: WorkspaceSource
    workspace: Workspace
    diagnostics: tuple[Diagnostic, ...]
    structurizr_version: str | None = None
