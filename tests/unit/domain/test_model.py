"""Unit tests for the internal C4 model invariants."""

from __future__ import annotations

import pytest

from architecture_guardian.domain.exceptions import DomainValidationError
from architecture_guardian.domain.model import (
    ArchitectureModel,
    Element,
    ElementType,
    Relationship,
    View,
    ViewType,
    Workspace,
)


def _element(
    element_id: str,
    element_type: ElementType,
    name: str,
    *,
    parent_id: str | None = None,
    architecture_id: str | None = None,
    instance_of_id: str | None = None,
    environment: str | None = None,
) -> Element:
    return Element(
        id=element_id,
        structurizr_id=element_id,
        type=element_type,
        name=name,
        description=f"{name} description",
        technology="Python" if element_type is ElementType.CONTAINER else "",
        architecture_id=architecture_id,
        parent_id=parent_id,
        instance_of_id=instance_of_id,
        environment=environment,
    )


def _valid_model() -> ArchitectureModel:
    person = _element("1", ElementType.PERSON, "User", architecture_id="person-user")
    system = _element(
        "2",
        ElementType.SOFTWARE_SYSTEM,
        "System",
        architecture_id="system-main",
    )
    container = _element(
        "3",
        ElementType.CONTAINER,
        "API",
        parent_id="2",
        architecture_id="container-api",
    )
    component = _element(
        "4",
        ElementType.COMPONENT,
        "Component",
        parent_id="3",
        architecture_id="component-core",
    )
    relationship = Relationship(
        id="5",
        structurizr_id="5",
        source_id="3",
        destination_id="4",
        description="Uses",
        architecture_id="rel-api-component",
    )
    view = View(
        key="Context",
        name="System Context",
        type=ViewType.SYSTEM_CONTEXT,
        element_ids=("1", "2"),
        relationship_ids=("5",),
    )
    return ArchitectureModel(
        elements=(person, system, container, component),
        relationships=(relationship,),
        views=(view,),
    )


def test_valid_model_exposes_elements_and_relationships() -> None:
    model = _valid_model()

    assert model.element("3").name == "API"
    assert model.relationship("5").source_id == "3"


def test_duplicate_element_id_is_rejected() -> None:
    first = _element("1", ElementType.PERSON, "A")
    second = _element("1", ElementType.PERSON, "B")

    with pytest.raises(DomainValidationError, match="Duplicate element id"):
        ArchitectureModel(elements=(first, second), relationships=(), views=())


def test_duplicate_relationship_id_is_rejected() -> None:
    person = _element("1", ElementType.PERSON, "A")
    system = _element("2", ElementType.SOFTWARE_SYSTEM, "B")
    first = Relationship(
        id="3",
        structurizr_id="3",
        source_id="1",
        destination_id="2",
        description="First",
    )
    second = Relationship(
        id="3",
        structurizr_id="3",
        source_id="2",
        destination_id="1",
        description="Second",
    )

    with pytest.raises(DomainValidationError, match="Duplicate relationship id"):
        ArchitectureModel(
            elements=(person, system),
            relationships=(first, second),
            views=(),
        )


def test_unknown_relationship_destination_is_rejected() -> None:
    person = _element("1", ElementType.PERSON, "A")
    relationship = Relationship(
        id="2",
        structurizr_id="2",
        source_id="1",
        destination_id="999",
        description="Broken",
    )

    with pytest.raises(DomainValidationError, match="unknown destination"):
        ArchitectureModel(elements=(person,), relationships=(relationship,), views=())


def test_duplicate_architecture_id_is_rejected() -> None:
    first = _element("1", ElementType.PERSON, "A", architecture_id="same")
    second = _element("2", ElementType.PERSON, "B", architecture_id="same")

    with pytest.raises(DomainValidationError, match="Duplicate element architecture_id"):
        ArchitectureModel(elements=(first, second), relationships=(), views=())


def test_view_referencing_unknown_element_is_rejected() -> None:
    person = _element("1", ElementType.PERSON, "A")
    view = View(
        key="Context",
        name="Context",
        type=ViewType.SYSTEM_CONTEXT,
        element_ids=("999",),
    )

    with pytest.raises(DomainValidationError, match="unknown element"):
        ArchitectureModel(elements=(person,), relationships=(), views=(view,))


def test_container_instance_requires_instance_of_reference() -> None:
    deployment_node = _element(
        "1",
        ElementType.DEPLOYMENT_NODE,
        "Server",
        environment="Production",
    )
    instance = Element(
        id="2",
        structurizr_id="2",
        type=ElementType.CONTAINER_INSTANCE,
        name="API",
        parent_id="1",
        instance_of_id="999",
        environment="Production",
    )

    with pytest.raises(DomainValidationError, match="unknown instance_of"):
        ArchitectureModel(
            elements=(deployment_node, instance),
            relationships=(),
            views=(),
        )


def test_workspace_requires_a_name() -> None:
    with pytest.raises(DomainValidationError, match="Workspace name"):
        Workspace(
            id=None,
            name=" ",
            description="",
            model=ArchitectureModel(elements=(), relationships=(), views=()),
        )
