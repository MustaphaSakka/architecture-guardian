"""Map the official Structurizr JSON export to the internal C4 model."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any, cast

from architecture_guardian.application.dto import MappingResult
from architecture_guardian.application.exceptions import (
    JsonMappingError,
    LoadErrorCode,
    ModelInvariantError,
)
from architecture_guardian.domain.diagnostics import (
    Diagnostic,
    DiagnosticCode,
    DiagnosticSeverity,
)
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

_LOGICAL_ELEMENT_TYPES = {
    ElementType.PERSON,
    ElementType.SOFTWARE_SYSTEM,
    ElementType.CONTAINER,
    ElementType.COMPONENT,
}

_ELEMENT_FIELDS = {
    "id",
    "name",
    "description",
    "technology",
    "tags",
    "properties",
    "relationships",
    "containers",
    "components",
    "location",
    "url",
    "group",
    "documentation",
    "perspectives",
}
_DEPLOYMENT_NODE_FIELDS = _ELEMENT_FIELDS | {
    "environment",
    "instances",
    "containerInstances",
    "softwareSystemInstances",
    "children",
    "deploymentNodes",
}
_CONTAINER_INSTANCE_FIELDS = _ELEMENT_FIELDS | {
    "containerId",
    "instanceId",
    "environment",
}
_RELATIONSHIP_FIELDS = {
    "id",
    "sourceId",
    "destinationId",
    "description",
    "technology",
    "tags",
    "properties",
    "linkedRelationshipId",
    "url",
}
_WORKSPACE_FIELDS = {
    "id",
    "name",
    "description",
    "model",
    "views",
    "properties",
    "documentation",
    "configuration",
}
_MODEL_FIELDS = {
    "people",
    "softwareSystems",
    "deploymentNodes",
    "relationships",
    "customElements",
}
_VIEW_COLLECTIONS = {
    "systemContextViews": ViewType.SYSTEM_CONTEXT,
    "containerViews": ViewType.CONTAINER,
    "componentViews": ViewType.COMPONENT,
    "deploymentViews": ViewType.DEPLOYMENT,
}
_VIEW_FIELDS = {
    "key",
    "name",
    "elements",
    "relationships",
    "softwareSystemId",
    "containerId",
    "environment",
    "automaticLayout",
    "order",
    "externalSoftwareSystemBoundariesVisible",
    "externalContainerBoundariesVisible",
    "enterpriseBoundaryVisible",
}


def _structure_error(path: str, expected: str) -> JsonMappingError:
    return JsonMappingError(
        LoadErrorCode.JSON_STRUCTURE_INVALID,
        f"Invalid Structurizr JSON structure at {path}: expected {expected}.",
    )


def _as_mapping(value: object, path: str) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise _structure_error(path, "an object")
    return cast("dict[str, Any]", value)


def _as_list(value: object, path: str) -> list[Any]:
    if not isinstance(value, list):
        raise _structure_error(path, "an array")
    return value


def _required_text(mapping: Mapping[str, Any], key: str, path: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        raise _structure_error(f"{path}.{key}", "a non-empty string")
    return value


def _optional_text(value: object, path: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise _structure_error(path, "a string")
    return value


def _required_identifier(value: object, path: str) -> str:
    if isinstance(value, int):
        return str(value)
    if not isinstance(value, str) or not value.strip():
        raise _structure_error(path, "a non-empty identifier")
    return value


def _optional_identifier(value: object, path: str) -> str | None:
    if value is None:
        return None
    if isinstance(value, int):
        return str(value)
    if not isinstance(value, str):
        raise _structure_error(path, "an identifier")
    return value if value.strip() else None


def _optional_int(value: object, path: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value)
    raise _structure_error(path, "an integer")


def _tags(value: object, path: str) -> frozenset[str]:
    if value is None:
        return frozenset()
    if not isinstance(value, str):
        raise _structure_error(path, "a comma-separated string")
    return frozenset(tag.strip() for tag in value.split(",") if tag.strip())


def _properties(value: object, path: str) -> dict[str, str]:
    if value is None:
        return {}
    raw = _as_mapping(value, path)
    properties: dict[str, str] = {}
    for key, property_value in raw.items():
        if not isinstance(key, str) or not key.strip():
            raise _structure_error(path, "string property keys")
        if not isinstance(property_value, str):
            raise _structure_error(f"{path}.{key}", "a string property value")
        properties[key] = property_value
    return properties


def _diagnose_unknown_fields(
    raw: Mapping[str, Any],
    known_fields: set[str],
    path: str,
    diagnostics: list[Diagnostic],
) -> None:
    for field in raw:
        if field not in known_fields:
            diagnostics.append(
                Diagnostic(
                    code=DiagnosticCode.UNSUPPORTED_FIELD,
                    severity=DiagnosticSeverity.WARNING,
                    message=f"Unsupported field '{field}' was not mapped.",
                    path=f"{path}.{field}",
                )
            )


def _is_empty_value(value: object) -> bool:
    if value is None or value == "" or value == [] or value == {}:
        return True
    if isinstance(value, dict):
        return all(_is_empty_value(item) for item in value.values())
    if isinstance(value, list):
        return all(_is_empty_value(item) for item in value)
    return False


def _diagnose_unmapped_content(
    raw: Mapping[str, Any],
    field: str,
    path: str,
    code: DiagnosticCode,
    diagnostics: list[Diagnostic],
) -> None:
    value = raw.get(field)
    if _is_empty_value(value):
        return
    diagnostics.append(
        Diagnostic(
            code=code,
            severity=DiagnosticSeverity.WARNING,
            message=f"Non-empty '{field}' content was not mapped.",
            path=f"{path}.{field}",
        )
    )


class JsonWorkspaceMapper:
    """Convert a Structurizr JSON object into the internal model."""

    def map_json_text(self, text: str) -> MappingResult:
        """Parse and map a JSON export."""
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise JsonMappingError(
                LoadErrorCode.JSON_INVALID,
                "The Structurizr export is not valid JSON.",
            ) from exc
        return self.map_payload(payload)

    def map_payload(self, payload: object) -> MappingResult:
        """Map a parsed JSON object."""
        diagnostics: list[Diagnostic] = []
        raw = _as_mapping(payload, "workspace")
        _diagnose_unknown_fields(raw, _WORKSPACE_FIELDS, "workspace", diagnostics)
        _diagnose_unmapped_content(
            raw,
            "documentation",
            "workspace",
            DiagnosticCode.UNMAPPED_DOCUMENTATION,
            diagnostics,
        )
        _diagnose_unmapped_content(
            raw,
            "configuration",
            "workspace",
            DiagnosticCode.UNMAPPED_CONFIGURATION,
            diagnostics,
        )

        workspace_id = _optional_identifier(raw.get("id"), "workspace.id")
        name = _required_text(raw, "name", "workspace")
        description = _optional_text(raw.get("description"), "workspace.description")
        model_raw = _as_mapping(raw.get("model"), "workspace.model")
        _diagnose_unknown_fields(model_raw, _MODEL_FIELDS, "workspace.model", diagnostics)

        elements: list[Element] = []
        relationships: list[Relationship] = []
        self._extract_people(model_raw, elements, relationships, diagnostics)
        self._extract_software_systems(model_raw, elements, relationships, diagnostics)
        self._extract_deployment_nodes(model_raw, elements, relationships, diagnostics)
        self._extract_top_level_relationships(model_raw, relationships, diagnostics)
        self._diagnose_unsupported_model_collections(model_raw, diagnostics)

        views = self._extract_views(raw.get("views"), diagnostics)
        metadata = _properties(raw.get("properties"), "workspace.properties")
        metadata.pop("structurizr.dsl", None)

        try:
            model = ArchitectureModel(
                elements=tuple(elements),
                relationships=tuple(relationships),
                views=tuple(views),
            )
            workspace = Workspace(
                id=workspace_id,
                name=name,
                description=description,
                model=model,
                metadata=metadata,
            )
        except DomainValidationError as exc:
            raise ModelInvariantError(
                LoadErrorCode.MODEL_INVARIANT_VIOLATION,
                f"Internal architecture model invariant violated: {exc}",
            ) from exc

        return MappingResult(workspace=workspace, diagnostics=tuple(diagnostics))

    def _diagnose_unsupported_model_collections(
        self,
        model_raw: Mapping[str, Any],
        diagnostics: list[Diagnostic],
    ) -> None:
        if model_raw.get("customElements"):
            diagnostics.append(
                Diagnostic(
                    code=DiagnosticCode.UNSUPPORTED_ELEMENT_COLLECTION,
                    severity=DiagnosticSeverity.WARNING,
                    message="Custom elements are not supported and were not mapped.",
                    path="workspace.model.customElements",
                )
            )

    def _extract_people(
        self,
        model_raw: Mapping[str, Any],
        elements: list[Element],
        relationships: list[Relationship],
        diagnostics: list[Diagnostic],
    ) -> None:
        raw_people = model_raw.get("people")
        if raw_people is None:
            return
        for index, raw_person in enumerate(_as_list(raw_people, "workspace.model.people")):
            path = f"workspace.model.people[{index}]"
            element = self._element(
                raw_person,
                ElementType.PERSON,
                path,
                diagnostics,
            )
            elements.append(element)
            self._extract_relationships(raw_person, path, relationships, diagnostics)

    def _extract_software_systems(
        self,
        model_raw: Mapping[str, Any],
        elements: list[Element],
        relationships: list[Relationship],
        diagnostics: list[Diagnostic],
    ) -> None:
        raw_systems = model_raw.get("softwareSystems")
        if raw_systems is None:
            return
        for index, raw_system in enumerate(
            _as_list(raw_systems, "workspace.model.softwareSystems")
        ):
            path = f"workspace.model.softwareSystems[{index}]"
            system = self._element(
                raw_system,
                ElementType.SOFTWARE_SYSTEM,
                path,
                diagnostics,
            )
            elements.append(system)
            self._extract_relationships(raw_system, path, relationships, diagnostics)
            self._extract_containers(
                raw_system,
                system,
                elements,
                relationships,
                diagnostics,
                system_path=path,
            )

    def _extract_containers(
        self,
        raw_system: object,
        system: Element,
        elements: list[Element],
        relationships: list[Relationship],
        diagnostics: list[Diagnostic],
        *,
        system_path: str,
    ) -> None:
        system_raw = _as_mapping(raw_system, system_path)
        raw_containers = system_raw.get("containers")
        if raw_containers is None:
            return
        for index, raw_container in enumerate(
            _as_list(raw_containers, f"{system_path}.containers")
        ):
            path = f"{system_path}.containers[{index}]"
            container = self._element(
                raw_container,
                ElementType.CONTAINER,
                path,
                diagnostics,
                parent_id=system.id,
            )
            elements.append(container)
            self._extract_relationships(raw_container, path, relationships, diagnostics)
            self._extract_components(
                raw_container,
                container,
                elements,
                relationships,
                diagnostics,
                container_path=path,
            )

    def _extract_components(
        self,
        raw_container: object,
        container: Element,
        elements: list[Element],
        relationships: list[Relationship],
        diagnostics: list[Diagnostic],
        *,
        container_path: str,
    ) -> None:
        container_raw = _as_mapping(raw_container, container_path)
        raw_components = container_raw.get("components")
        if raw_components is None:
            return
        for index, raw_component in enumerate(
            _as_list(raw_components, f"{container_path}.components")
        ):
            path = f"{container_path}.components[{index}]"
            component = self._element(
                raw_component,
                ElementType.COMPONENT,
                path,
                diagnostics,
                parent_id=container.id,
            )
            elements.append(component)
            self._extract_relationships(raw_component, path, relationships, diagnostics)

    def _extract_deployment_nodes(
        self,
        model_raw: Mapping[str, Any],
        elements: list[Element],
        relationships: list[Relationship],
        diagnostics: list[Diagnostic],
    ) -> None:
        raw_nodes = model_raw.get("deploymentNodes")
        if raw_nodes is None:
            return
        self._extract_deployment_node_list(
            _as_list(raw_nodes, "workspace.model.deploymentNodes"),
            parent_id=None,
            inherited_environment=None,
            path="workspace.model.deploymentNodes",
            elements=elements,
            relationships=relationships,
            diagnostics=diagnostics,
        )

    def _extract_deployment_node_list(
        self,
        raw_nodes: list[Any],
        *,
        parent_id: str | None,
        inherited_environment: str | None,
        path: str,
        elements: list[Element],
        relationships: list[Relationship],
        diagnostics: list[Diagnostic],
    ) -> None:
        for index, raw_node in enumerate(raw_nodes):
            node_path = f"{path}[{index}]"
            node_raw = _as_mapping(raw_node, node_path)
            environment = (
                _optional_text(node_raw.get("environment"), f"{node_path}.environment")
                or inherited_environment
            )
            if not environment:
                raise _structure_error(f"{node_path}.environment", "a non-empty string")
            node = self._element(
                raw_node,
                ElementType.DEPLOYMENT_NODE,
                node_path,
                diagnostics,
                parent_id=parent_id,
                environment=environment,
                expect_architecture_id=False,
                expect_description=False,
            )
            elements.append(node)
            self._extract_relationships(raw_node, node_path, relationships, diagnostics)
            self._extract_container_instances(
                node_raw,
                node,
                elements,
                relationships,
                diagnostics,
                node_path,
            )
            if node_raw.get("softwareSystemInstances"):
                diagnostics.append(
                    Diagnostic(
                        code=DiagnosticCode.UNSUPPORTED_ELEMENT_COLLECTION,
                        severity=DiagnosticSeverity.WARNING,
                        message="Software system instances are not supported and were not mapped.",
                        path=f"{node_path}.softwareSystemInstances",
                    )
                )
            nested_nodes = node_raw.get("children", node_raw.get("deploymentNodes"))
            if nested_nodes:
                self._extract_deployment_node_list(
                    _as_list(nested_nodes, f"{node_path}.children"),
                    parent_id=node.id,
                    inherited_environment=environment,
                    path=f"{node_path}.children",
                    elements=elements,
                    relationships=relationships,
                    diagnostics=diagnostics,
                )

    def _extract_container_instances(
        self,
        node_raw: Mapping[str, Any],
        node: Element,
        elements: list[Element],
        relationships: list[Relationship],
        diagnostics: list[Diagnostic],
        node_path: str,
    ) -> None:
        raw_instances = node_raw.get("containerInstances")
        if raw_instances is None:
            return
        for index, raw_instance in enumerate(
            _as_list(raw_instances, f"{node_path}.containerInstances")
        ):
            path = f"{node_path}.containerInstances[{index}]"
            instance_raw = _as_mapping(raw_instance, path)
            container_id = _required_identifier(
                instance_raw.get("containerId"),
                f"{path}.containerId",
            )
            container = next(
                (
                    element
                    for element in elements
                    if element.id == container_id and element.type is ElementType.CONTAINER
                ),
                None,
            )
            if container is None:
                raise _structure_error(
                    f"{path}.containerId",
                    "a reference to a known container",
                )
            environment = (
                _optional_text(instance_raw.get("environment"), f"{path}.environment")
                or node.environment
            )
            if not environment:
                raise _structure_error(f"{path}.environment", "a non-empty string")
            instance = self._element(
                raw_instance,
                ElementType.CONTAINER_INSTANCE,
                path,
                diagnostics,
                parent_id=node.id,
                instance_of_id=container_id,
                environment=environment,
                name_override=container.name,
                expect_architecture_id=False,
                expect_description=False,
            )
            elements.append(instance)
            self._extract_relationships(raw_instance, path, relationships, diagnostics)

    def _extract_top_level_relationships(
        self,
        model_raw: Mapping[str, Any],
        relationships: list[Relationship],
        diagnostics: list[Diagnostic],
    ) -> None:
        raw_relationships = model_raw.get("relationships")
        if raw_relationships is None:
            return
        for index, raw_relationship in enumerate(
            _as_list(raw_relationships, "workspace.model.relationships")
        ):
            path = f"workspace.model.relationships[{index}]"
            relationships.append(self._relationship(raw_relationship, path, diagnostics))

    def _extract_relationships(
        self,
        raw_element: object,
        element_path: str,
        relationships: list[Relationship],
        diagnostics: list[Diagnostic],
    ) -> None:
        element_raw = _as_mapping(raw_element, element_path)
        raw_relationships = element_raw.get("relationships")
        if raw_relationships is None:
            return
        for index, raw_relationship in enumerate(
            _as_list(raw_relationships, f"{element_path}.relationships")
        ):
            path = f"{element_path}.relationships[{index}]"
            relationships.append(self._relationship(raw_relationship, path, diagnostics))

    def _element(
        self,
        raw_element: object,
        element_type: ElementType,
        path: str,
        diagnostics: list[Diagnostic],
        *,
        parent_id: str | None = None,
        instance_of_id: str | None = None,
        environment: str | None = None,
        name_override: str | None = None,
        expect_architecture_id: bool = True,
        expect_description: bool = True,
    ) -> Element:
        raw = _as_mapping(raw_element, path)
        known_fields = (
            _DEPLOYMENT_NODE_FIELDS
            if element_type is ElementType.DEPLOYMENT_NODE
            else _CONTAINER_INSTANCE_FIELDS
            if element_type is ElementType.CONTAINER_INSTANCE
            else _ELEMENT_FIELDS
        )
        _diagnose_unknown_fields(raw, known_fields, path, diagnostics)
        _diagnose_unmapped_content(
            raw,
            "documentation",
            path,
            DiagnosticCode.UNMAPPED_DOCUMENTATION,
            diagnostics,
        )
        for field in ("url", "group", "perspectives"):
            if raw.get(field):
                diagnostics.append(
                    Diagnostic(
                        code=DiagnosticCode.UNSUPPORTED_FIELD,
                        severity=DiagnosticSeverity.WARNING,
                        message=f"Field '{field}' is not mapped.",
                        path=f"{path}.{field}",
                    )
                )

        structurizr_id = _required_identifier(raw.get("id"), f"{path}.id")
        name = name_override if name_override is not None else _required_text(raw, "name", path)
        if not name.strip():
            raise _structure_error(f"{path}.name", "a non-empty string")
        description = _optional_text(raw.get("description"), f"{path}.description")
        technology = _optional_text(raw.get("technology"), f"{path}.technology")
        properties = _properties(raw.get("properties"), f"{path}.properties")
        architecture_id = self._architecture_id(
            properties, path, diagnostics, expect_architecture_id
        )
        if expect_description and not description.strip():
            diagnostics.append(
                Diagnostic(
                    code=DiagnosticCode.MISSING_DESCRIPTION,
                    severity=DiagnosticSeverity.INFO,
                    message="Element has no description.",
                    path=f"{path}.description",
                )
            )
        if (
            element_type in {ElementType.CONTAINER, ElementType.COMPONENT}
            and not technology.strip()
        ):
            diagnostics.append(
                Diagnostic(
                    code=DiagnosticCode.MISSING_TECHNOLOGY,
                    severity=DiagnosticSeverity.INFO,
                    message="Container or component has no technology.",
                    path=f"{path}.technology",
                )
            )

        return Element(
            id=structurizr_id,
            structurizr_id=structurizr_id,
            type=element_type,
            name=name,
            description=description,
            technology=technology,
            tags=_tags(raw.get("tags"), f"{path}.tags"),
            properties=properties,
            parent_id=parent_id,
            architecture_id=architecture_id,
            instance_of_id=instance_of_id,
            environment=environment,
            location=(_optional_text(raw.get("location"), f"{path}.location") or None),
            instances=_optional_int(raw.get("instances"), f"{path}.instances"),
            instance_id=_optional_int(raw.get("instanceId"), f"{path}.instanceId"),
        )

    def _relationship(
        self,
        raw_relationship: object,
        path: str,
        diagnostics: list[Diagnostic],
    ) -> Relationship:
        raw = _as_mapping(raw_relationship, path)
        _diagnose_unknown_fields(raw, _RELATIONSHIP_FIELDS, path, diagnostics)
        if raw.get("url"):
            diagnostics.append(
                Diagnostic(
                    code=DiagnosticCode.UNSUPPORTED_FIELD,
                    severity=DiagnosticSeverity.WARNING,
                    message="Relationship field 'url' is not mapped.",
                    path=f"{path}.url",
                )
            )
        structurizr_id = _required_identifier(raw.get("id"), f"{path}.id")
        source_id = _required_identifier(raw.get("sourceId"), f"{path}.sourceId")
        destination_id = _required_identifier(
            raw.get("destinationId"),
            f"{path}.destinationId",
        )
        linked_relationship_id = _optional_identifier(
            raw.get("linkedRelationshipId"),
            f"{path}.linkedRelationshipId",
        )
        properties = _properties(raw.get("properties"), f"{path}.properties")
        architecture_id = self._architecture_id(
            properties,
            path,
            diagnostics,
            expect_architecture_id=linked_relationship_id is None,
        )
        description = _optional_text(raw.get("description"), f"{path}.description")
        if linked_relationship_id is None and not description.strip():
            diagnostics.append(
                Diagnostic(
                    code=DiagnosticCode.MISSING_DESCRIPTION,
                    severity=DiagnosticSeverity.INFO,
                    message="Relationship has no description.",
                    path=f"{path}.description",
                )
            )
        return Relationship(
            id=structurizr_id,
            structurizr_id=structurizr_id,
            source_id=source_id,
            destination_id=destination_id,
            description=description,
            technology=_optional_text(raw.get("technology"), f"{path}.technology"),
            tags=_tags(raw.get("tags"), f"{path}.tags"),
            properties=properties,
            architecture_id=architecture_id,
            linked_relationship_id=linked_relationship_id,
        )

    def _architecture_id(
        self,
        properties: Mapping[str, str],
        path: str,
        diagnostics: list[Diagnostic],
        expect_architecture_id: bool,
    ) -> str | None:
        architecture_id = properties.get("architecture.id")
        if architecture_id is None:
            if expect_architecture_id:
                diagnostics.append(
                    Diagnostic(
                        code=DiagnosticCode.MISSING_ARCHITECTURE_ID,
                        severity=DiagnosticSeverity.INFO,
                        message="No architecture.id property is declared.",
                        path=f"{path}.properties.architecture.id",
                    )
                )
            return None
        if not architecture_id.strip():
            diagnostics.append(
                Diagnostic(
                    code=DiagnosticCode.EMPTY_ARCHITECTURE_ID,
                    severity=DiagnosticSeverity.WARNING,
                    message="architecture.id is empty.",
                    path=f"{path}.properties.architecture.id",
                )
            )
            return None
        return architecture_id

    def _extract_views(
        self,
        raw_views: object,
        diagnostics: list[Diagnostic],
    ) -> list[View]:
        if raw_views is None:
            return []
        views_raw = _as_mapping(raw_views, "workspace.views")
        views: list[View] = []
        for collection, view_type in _VIEW_COLLECTIONS.items():
            raw_collection = views_raw.get(collection)
            if raw_collection is None:
                continue
            for index, raw_view in enumerate(
                _as_list(raw_collection, f"workspace.views.{collection}")
            ):
                path = f"workspace.views.{collection}[{index}]"
                views.append(self._view(raw_view, view_type, path, diagnostics))
        _diagnose_unmapped_content(
            views_raw,
            "configuration",
            "workspace.views",
            DiagnosticCode.UNMAPPED_CONFIGURATION,
            diagnostics,
        )
        for collection in views_raw:
            if collection not in _VIEW_COLLECTIONS and collection != "configuration":
                diagnostics.append(
                    Diagnostic(
                        code=DiagnosticCode.UNSUPPORTED_VIEW_COLLECTION,
                        severity=DiagnosticSeverity.WARNING,
                        message=f"View collection '{collection}' is not supported.",
                        path=f"workspace.views.{collection}",
                    )
                )
        return views

    def _view(
        self,
        raw_view: object,
        view_type: ViewType,
        path: str,
        diagnostics: list[Diagnostic],
    ) -> View:
        raw = _as_mapping(raw_view, path)
        _diagnose_unknown_fields(raw, _VIEW_FIELDS, path, diagnostics)
        key = _required_text(raw, "key", path)
        name = _required_text(raw, "name", path)
        return View(
            key=key,
            name=name,
            type=view_type,
            element_ids=self._view_references(raw.get("elements"), f"{path}.elements"),
            relationship_ids=self._view_references(
                raw.get("relationships"),
                f"{path}.relationships",
            ),
            software_system_id=_optional_identifier(
                raw.get("softwareSystemId"),
                f"{path}.softwareSystemId",
            ),
            container_id=_optional_identifier(raw.get("containerId"), f"{path}.containerId"),
            environment=(_optional_text(raw.get("environment"), f"{path}.environment") or None),
        )

    def _view_references(self, raw_references: object, path: str) -> tuple[str, ...]:
        if raw_references is None:
            return ()
        references: list[str] = []
        for index, raw_reference in enumerate(_as_list(raw_references, path)):
            reference = _as_mapping(raw_reference, f"{path}[{index}]")
            references.append(_required_identifier(reference.get("id"), f"{path}[{index}].id"))
        return tuple(references)
