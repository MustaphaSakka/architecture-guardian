"""Unit tests for the Structurizr JSON mapper, independent from the WAR."""

from __future__ import annotations

from pathlib import Path

import pytest

from architecture_guardian.application.dto import MappingResult
from architecture_guardian.application.exceptions import (
    JsonMappingError,
    LoadErrorCode,
    ModelInvariantError,
)
from architecture_guardian.domain.diagnostics import DiagnosticCode
from architecture_guardian.domain.model import ElementType, ViewType
from architecture_guardian.infrastructure.structurizr.mapper import JsonWorkspaceMapper

_FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "structurizr"


def _map_fixture(name: str) -> MappingResult:
    return JsonWorkspaceMapper().map_json_text((_FIXTURES / name).read_text(encoding="utf-8"))


def test_maps_complete_workspace() -> None:
    result = _map_fixture("complete.json")
    model = result.workspace.model

    assert result.workspace.name == "Gestion des Interventions"
    assert result.workspace.id == "0"
    assert len(model.elements) == 22
    assert len(model.relationships) == 20
    assert {view.type for view in model.views} == {
        ViewType.SYSTEM_CONTEXT,
        ViewType.CONTAINER,
        ViewType.COMPONENT,
        ViewType.DEPLOYMENT,
    }
    assert result.diagnostics == ()
    assert "structurizr.dsl" not in result.workspace.metadata

    api = next(element for element in model.elements if element.name.startswith("API de gestion"))
    assert api.type is ElementType.CONTAINER
    assert api.id == api.structurizr_id
    assert api.architecture_id == "container-api"
    assert "api" in api.tags
    assert api.properties["security.authentication"] == "OIDC"

    relationship = next(
        item for item in model.relationships if item.architecture_id == "rel-api-database"
    )
    assert model.element(relationship.source_id).name.startswith("API de gestion")
    assert model.element(relationship.destination_id).name == "Base de données"
    assert relationship.technology == "JDBC"

    deployment_nodes = [
        element for element in model.elements if element.type is ElementType.DEPLOYMENT_NODE
    ]
    container_instances = [
        element for element in model.elements if element.type is ElementType.CONTAINER_INSTANCE
    ]
    assert len(deployment_nodes) == 3
    assert len(container_instances) == 4
    assert all(node.instances == 1 for node in deployment_nodes)
    assert all(instance.instance_of_id for instance in container_instances)
    assert all(instance.parent_id for instance in container_instances)
    assert all(instance.instance_id == 1 for instance in container_instances)


def test_maps_compliant_workspace_without_diagnostics() -> None:
    result = _map_fixture("compliant.json")

    assert len(result.workspace.model.elements) == 10
    assert len(result.workspace.model.relationships) == 11
    assert {view.type for view in result.workspace.model.views} == {
        ViewType.SYSTEM_CONTEXT,
        ViewType.CONTAINER,
    }
    assert result.diagnostics == ()


def test_incomplete_workspace_produces_structured_diagnostics() -> None:
    result = _map_fixture("incomplete.json")
    codes = {diagnostic.code for diagnostic in result.diagnostics}

    assert DiagnosticCode.MISSING_ARCHITECTURE_ID in codes
    assert DiagnosticCode.MISSING_TECHNOLOGY in codes
    assert all(diagnostic.path for diagnostic in result.diagnostics)


def test_maps_deployment_elements_and_view() -> None:
    result = _map_fixture("deployment.json")
    model = result.workspace.model

    assert any(element.type is ElementType.DEPLOYMENT_NODE for element in model.elements)
    assert any(element.type is ElementType.CONTAINER_INSTANCE for element in model.elements)
    deployment_view = next(view for view in model.views if view.type is ViewType.DEPLOYMENT)
    element_ids = {element.id for element in model.elements}
    assert deployment_view.environment == "Production"
    assert deployment_view.element_ids
    assert all(element_id in element_ids for element_id in deployment_view.element_ids)


def test_invalid_json_is_rejected() -> None:
    with pytest.raises(JsonMappingError) as error:
        JsonWorkspaceMapper().map_json_text("{not-json")

    assert error.value.code is LoadErrorCode.JSON_INVALID


def test_missing_model_is_rejected() -> None:
    with pytest.raises(JsonMappingError) as error:
        JsonWorkspaceMapper().map_payload({"name": "No model"})

    assert error.value.code is LoadErrorCode.JSON_STRUCTURE_INVALID


def test_duplicate_element_id_is_rejected() -> None:
    with pytest.raises(ModelInvariantError) as error:
        _map_fixture("duplicate-element-id.json")

    assert error.value.code is LoadErrorCode.MODEL_INVARIANT_VIOLATION


def test_unknown_relationship_destination_is_rejected() -> None:
    with pytest.raises(ModelInvariantError) as error:
        _map_fixture("unknown-relationship.json")

    assert error.value.code is LoadErrorCode.MODEL_INVARIANT_VIOLATION


def test_duplicate_architecture_id_is_rejected() -> None:
    with pytest.raises(ModelInvariantError) as error:
        _map_fixture("duplicate-architecture-id.json")

    assert error.value.code is LoadErrorCode.MODEL_INVARIANT_VIOLATION


def test_view_referencing_unknown_element_is_rejected() -> None:
    with pytest.raises(ModelInvariantError) as error:
        _map_fixture("view-unknown-element.json")

    assert error.value.code is LoadErrorCode.MODEL_INVARIANT_VIOLATION


def test_unsupported_content_is_reported_without_failing() -> None:
    result = _map_fixture("unsupported.json")
    codes = {diagnostic.code for diagnostic in result.diagnostics}

    assert DiagnosticCode.UNSUPPORTED_ELEMENT_COLLECTION in codes
    assert DiagnosticCode.UNSUPPORTED_VIEW_COLLECTION in codes
    assert DiagnosticCode.UNSUPPORTED_FIELD in codes
    assert DiagnosticCode.UNMAPPED_DOCUMENTATION in codes
    assert result.workspace.metadata["custom.property"] == "kept"
    assert "structurizr.dsl" not in result.workspace.metadata
