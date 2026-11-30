"""Integration tests using the real Structurizr WAR and Java runtime."""

from __future__ import annotations

import shutil

import pytest

from architecture_guardian.application.dto import WorkspaceSource
from architecture_guardian.application.exceptions import (
    LoadErrorCode,
    StructurizrValidationError,
)
from architecture_guardian.domain.diagnostics import DiagnosticCode
from architecture_guardian.domain.model import ElementType, ViewType
from architecture_guardian.infrastructure.config import Settings
from architecture_guardian.infrastructure.structurizr.integrity import sha256_file
from architecture_guardian.infrastructure.structurizr.loader import StructurizrArchitectureLoader
from architecture_guardian.infrastructure.structurizr.version import STRUCTURIZR_WAR_SHA256

_SETTINGS = Settings()
_WAR = _SETTINGS.structurizr_war_path.resolve()
_ARCHITECTURE_ROOT = _SETTINGS.workspace_root.resolve()

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not _WAR.is_file() or shutil.which("java") is None,
        reason="Structurizr WAR or Java is not available",
    ),
]


@pytest.fixture(scope="module")
def loader() -> StructurizrArchitectureLoader:
    return StructurizrArchitectureLoader(
        war_path=_WAR,
        war_sha256=STRUCTURIZR_WAR_SHA256,
        allowed_root=_ARCHITECTURE_ROOT,
        timeout_seconds=120,
    )


def test_war_sha256_matches_pinned_value() -> None:
    assert sha256_file(_WAR) == STRUCTURIZR_WAR_SHA256


async def test_complete_workspace_loads_with_all_views(
    loader: StructurizrArchitectureLoader,
) -> None:
    loaded = await loader.load(WorkspaceSource("workspace.dsl"))
    model = loaded.workspace.model

    assert loaded.workspace.name == "Gestion des Interventions"
    assert loaded.structurizr_version == "2026.09.19"
    assert len(model.elements) == 22
    assert len(model.relationships) == 20
    assert {view.type for view in model.views} == {
        ViewType.SYSTEM_CONTEXT,
        ViewType.CONTAINER,
        ViewType.COMPONENT,
        ViewType.DEPLOYMENT,
    }
    assert loaded.diagnostics == ()
    element_ids = {element.id for element in model.elements}
    assert all(element.structurizr_id for element in model.elements)
    assert all(element.id == element.structurizr_id for element in model.elements)
    assert all(
        relationship.source_id in element_ids and relationship.destination_id in element_ids
        for relationship in model.relationships
    )
    assert any(element.type is ElementType.DEPLOYMENT_NODE for element in model.elements)
    assert any(element.type is ElementType.CONTAINER_INSTANCE for element in model.elements)

    api = next(element for element in model.elements if element.name.startswith("API de gestion"))
    assert api.architecture_id == "container-api"
    assert api.properties["security.authentication"] == "OIDC"


async def test_compliant_workspace_loads(
    loader: StructurizrArchitectureLoader,
) -> None:
    loaded = await loader.load(WorkspaceSource("examples/interventions-compliant.dsl"))

    assert len(loaded.workspace.model.elements) == 10
    assert len(loaded.workspace.model.relationships) == 11
    assert {view.type for view in loaded.workspace.model.views} == {
        ViewType.SYSTEM_CONTEXT,
        ViewType.CONTAINER,
    }
    assert loaded.diagnostics == ()


async def test_incomplete_workspace_reports_diagnostics(
    loader: StructurizrArchitectureLoader,
) -> None:
    loaded = await loader.load(WorkspaceSource("examples/interventions-incomplete.dsl"))
    codes = {diagnostic.code for diagnostic in loaded.diagnostics}

    assert DiagnosticCode.MISSING_ARCHITECTURE_ID in codes
    assert DiagnosticCode.MISSING_TECHNOLOGY in codes


async def test_invalid_dsl_is_rejected(
    loader: StructurizrArchitectureLoader,
) -> None:
    with pytest.raises(StructurizrValidationError) as error:
        await loader.load(WorkspaceSource("examples/invalid.dsl"))

    assert error.value.code is LoadErrorCode.DSL_VALIDATION_FAILED
