"""Composition root for architecture loading."""

from __future__ import annotations

from architecture_guardian.application.use_cases import LoadArchitecture
from architecture_guardian.infrastructure.config import Settings
from architecture_guardian.infrastructure.structurizr import StructurizrArchitectureLoader


def create_architecture_loader(settings: Settings) -> StructurizrArchitectureLoader:
    """Build the Structurizr-backed architecture loader."""
    return StructurizrArchitectureLoader(
        war_path=settings.structurizr_war_path,
        war_sha256=settings.structurizr_war_sha256,
        allowed_root=settings.workspace_root,
        java_executable=settings.structurizr_java_executable,
        timeout_seconds=settings.structurizr_timeout_seconds,
        max_dsl_bytes=settings.max_dsl_bytes,
        max_export_json_bytes=settings.max_export_json_bytes,
    )


def create_load_architecture(settings: Settings) -> LoadArchitecture:
    """Build the load-architecture use case."""
    return LoadArchitecture(create_architecture_loader(settings))
