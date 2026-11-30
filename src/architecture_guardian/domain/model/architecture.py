"""Validated architecture model aggregate."""

from __future__ import annotations

from dataclasses import dataclass

from architecture_guardian.domain.exceptions import DomainValidationError
from architecture_guardian.domain.model.element import Element, ElementType
from architecture_guardian.domain.model.relationship import Relationship
from architecture_guardian.domain.model.view import View


@dataclass(frozen=True, slots=True)
class ArchitectureModel:
    """Elements, relationships and retained views with enforced invariants."""

    elements: tuple[Element, ...]
    relationships: tuple[Relationship, ...]
    views: tuple[View, ...]

    def __post_init__(self) -> None:
        elements_by_id = self._index_elements()
        self._validate_architecture_ids()
        self._validate_relationship_ids()
        self._validate_references(elements_by_id)
        self._validate_views(elements_by_id)

    def _index_elements(self) -> dict[str, Element]:
        elements_by_id: dict[str, Element] = {}
        for element in self.elements:
            if element.id in elements_by_id:
                raise DomainValidationError(f"Duplicate element id: {element.id}")
            elements_by_id[element.id] = element
        return elements_by_id

    def _validate_architecture_ids(self) -> None:
        element_architecture_ids: set[str] = set()
        for element in self.elements:
            if element.architecture_id is None:
                continue
            if element.architecture_id in element_architecture_ids:
                raise DomainValidationError(
                    f"Duplicate element architecture_id: {element.architecture_id}"
                )
            element_architecture_ids.add(element.architecture_id)

        relationship_architecture_ids: set[str] = set()
        for relationship in self.relationships:
            if relationship.architecture_id is None:
                continue
            if relationship.architecture_id in relationship_architecture_ids:
                raise DomainValidationError(
                    f"Duplicate relationship architecture_id: {relationship.architecture_id}"
                )
            relationship_architecture_ids.add(relationship.architecture_id)

    def _validate_relationship_ids(self) -> None:
        relationship_ids: set[str] = set()
        for relationship in self.relationships:
            if relationship.id in relationship_ids:
                raise DomainValidationError(f"Duplicate relationship id: {relationship.id}")
            relationship_ids.add(relationship.id)

    def _validate_references(self, elements_by_id: dict[str, Element]) -> None:
        for element in self.elements:
            if element.parent_id is not None and element.parent_id not in elements_by_id:
                raise DomainValidationError(
                    f"Element {element.id} references unknown parent {element.parent_id}"
                )
            if element.instance_of_id is not None and element.instance_of_id not in elements_by_id:
                raise DomainValidationError(
                    f"Element {element.id} references unknown instance_of {element.instance_of_id}"
                )
            self._validate_element_parent_type(element, elements_by_id)

        for relationship in self.relationships:
            if relationship.source_id not in elements_by_id:
                raise DomainValidationError(
                    f"Relationship {relationship.id} references unknown source "
                    f"{relationship.source_id}"
                )
            if relationship.destination_id not in elements_by_id:
                raise DomainValidationError(
                    f"Relationship {relationship.id} references unknown destination "
                    f"{relationship.destination_id}"
                )

    def _validate_element_parent_type(
        self,
        element: Element,
        elements_by_id: dict[str, Element],
    ) -> None:
        if element.type is ElementType.CONTAINER:
            parent = elements_by_id[element.parent_id] if element.parent_id else None
            if parent is None or parent.type is not ElementType.SOFTWARE_SYSTEM:
                raise DomainValidationError(
                    f"Container {element.id} must be nested in a software system"
                )
        elif element.type is ElementType.COMPONENT:
            parent = elements_by_id[element.parent_id] if element.parent_id else None
            if parent is None or parent.type is not ElementType.CONTAINER:
                raise DomainValidationError(f"Component {element.id} must be nested in a container")
        elif element.type is ElementType.CONTAINER_INSTANCE:
            parent = elements_by_id[element.parent_id] if element.parent_id else None
            if parent is None or parent.type is not ElementType.DEPLOYMENT_NODE:
                raise DomainValidationError(
                    f"Container instance {element.id} must be nested in a deployment node"
                )
            instance_of = elements_by_id[element.instance_of_id] if element.instance_of_id else None
            if instance_of is None or instance_of.type is not ElementType.CONTAINER:
                raise DomainValidationError(
                    f"Container instance {element.id} must reference a container"
                )
        elif element.type is ElementType.DEPLOYMENT_NODE and element.parent_id is not None:
            parent = elements_by_id[element.parent_id]
            if parent.type is not ElementType.DEPLOYMENT_NODE:
                raise DomainValidationError(
                    f"Deployment node {element.id} must be nested in a deployment node"
                )

    def _validate_views(self, elements_by_id: dict[str, Element]) -> None:
        relationship_ids = {relationship.id for relationship in self.relationships}
        view_keys: set[str] = set()
        for view in self.views:
            if view.key in view_keys:
                raise DomainValidationError(f"Duplicate view key: {view.key}")
            view_keys.add(view.key)
            for element_id in view.element_ids:
                if element_id not in elements_by_id:
                    raise DomainValidationError(
                        f"View {view.key} references unknown element {element_id}"
                    )
            for relationship_id in view.relationship_ids:
                if relationship_id not in relationship_ids:
                    raise DomainValidationError(
                        f"View {view.key} references unknown relationship {relationship_id}"
                    )

    def element(self, element_id: str) -> Element:
        """Return an element by id or raise ``KeyError``."""
        for element in self.elements:
            if element.id == element_id:
                return element
        raise KeyError(element_id)

    def relationship(self, relationship_id: str) -> Relationship:
        """Return a relationship by id or raise ``KeyError``."""
        for relationship in self.relationships:
            if relationship.id == relationship_id:
                return relationship
        raise KeyError(relationship_id)
