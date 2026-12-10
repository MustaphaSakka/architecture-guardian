"""Transformation of synthetic dataset cases into a safe M4 evaluation context."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from architecture_guardian.domain.model import (
    ArchitectureModel,
    Element,
    ElementType,
    Relationship,
    Workspace,
)
from architecture_guardian.domain.rules.enums import GateStatus, GlobalStatus
from architecture_guardian.domain.rules.quality_gate import QualityGateResult
from architecture_guardian.domain.rules.report import (
    EvaluationReport,
    EvaluationSummary,
)
from architecture_guardian.evaluation.models import DatasetCase

_ROOT_SYSTEM_NAME = "Dataset Root"
_ROOT_SYSTEM_BASE_ID = "__dataset_root__"

_TYPE_MAP = {
    "person": ElementType.PERSON,
    "software system": ElementType.SOFTWARE_SYSTEM,
    "container": ElementType.CONTAINER,
    "database": ElementType.CONTAINER,
    "component": ElementType.COMPONENT,
}
_DATABASE_TYPES = {"database"}


@dataclass(frozen=True, slots=True)
class AdaptationResult:
    evaluation: EvaluationReport | None
    relationship_map: Mapping[str, tuple[str, str]]
    warnings: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()


def adapt_case(
    case: DatasetCase,
    *,
    include_relationship_descriptions: bool = True,
) -> AdaptationResult:
    """Build an EvaluationReport without leaking expected outputs or case descriptions.

    Relationship descriptions are architectural facts but can also state the
    expected risk. They are configurable so both a realistic (B) and a
    bias-control (A) context can be produced.
    """
    architecture = case.payload.architecture
    errors: list[str] = []
    warnings: list[str] = []

    if not architecture.elements:
        errors.append("DATASET_EMPTY_ARCHITECTURE")

    elements_by_id: dict[str, object] = {}
    for element in architecture.elements:
        if element.id in elements_by_id:
            errors.append(f"DATASET_DUPLICATE_ELEMENT_ID:{element.id}")
        elements_by_id[element.id] = element

    element_types: dict[str, ElementType] = {}
    for element in architecture.elements:
        element_type = _TYPE_MAP.get(element.type.strip().lower())
        if element_type is None:
            errors.append(f"DATASET_UNSUPPORTED_ELEMENT_TYPE:{element.id}:{element.type}")
            continue
        element_types[element.id] = element_type
        if element.type.strip().lower() in _DATABASE_TYPES:
            warnings.append(f"DATABASE_MAPPED_TO_CONTAINER:{element.id}")

    root_id = _unique_root_id(elements_by_id)
    needs_root = any(
        element_types.get(element.id) is ElementType.CONTAINER and element.parent is None
        for element in architecture.elements
    )
    if needs_root:
        warnings.append("SYNTHETIC_PARENT_SYSTEM_ADDED")

    elements: list[Element] = []
    for element in architecture.elements:
        element_type = element_types.get(element.id)
        if element_type is None:
            continue

        parent_id = element.parent
        if element_type is ElementType.CONTAINER and parent_id is None:
            parent_id = root_id
        if element_type is ElementType.COMPONENT and parent_id is None:
            errors.append(f"DATASET_COMPONENT_WITHOUT_PARENT:{element.id}")
            continue
        if parent_id is not None and parent_id != root_id and parent_id not in elements_by_id:
            errors.append(f"DATASET_UNKNOWN_PARENT:{element.id}:{parent_id}")
            continue
        if parent_id is not None:
            parent_type = (
                ElementType.SOFTWARE_SYSTEM
                if parent_id == root_id
                else element_types.get(parent_id)
            )
            if (
                element_type is ElementType.CONTAINER
                and parent_type is not ElementType.SOFTWARE_SYSTEM
            ):
                errors.append(f"DATASET_INVALID_PARENT_TYPE:{element.id}:{parent_id}")
                continue
            if element_type is ElementType.COMPONENT and parent_type is not ElementType.CONTAINER:
                errors.append(f"DATASET_INVALID_PARENT_TYPE:{element.id}:{parent_id}")
                continue

        technology = "Database" if element.type.strip().lower() in _DATABASE_TYPES else ""
        elements.append(
            Element(
                id=element.id,
                structurizr_id=element.id,
                type=element_type,
                name=element.name,
                description="",
                technology=technology,
                properties={},
                parent_id=parent_id,
                architecture_id=element.id,
            )
        )

    if needs_root:
        elements.append(
            Element(
                id=root_id,
                structurizr_id=root_id,
                type=ElementType.SOFTWARE_SYSTEM,
                name=_ROOT_SYSTEM_NAME,
                description="",
            )
        )

    relationships: list[Relationship] = []
    relationship_map: dict[str, tuple[str, str]] = {}
    for index, relationship in enumerate(architecture.relationships, start=1):
        if relationship.source not in elements_by_id:
            errors.append(f"DATASET_UNKNOWN_RELATIONSHIP_SOURCE:{relationship.source}")
            continue
        if relationship.destination not in elements_by_id:
            errors.append(f"DATASET_UNKNOWN_RELATIONSHIP_DESTINATION:{relationship.destination}")
            continue
        relationship_id = f"rel-{index:02d}"
        relationship_map[relationship_id] = (
            relationship.source,
            relationship.destination,
        )
        relationships.append(
            Relationship(
                id=relationship_id,
                structurizr_id=relationship_id,
                source_id=relationship.source,
                destination_id=relationship.destination,
                description=(relationship.description if include_relationship_descriptions else ""),
                technology="",
                tags=frozenset(),
                properties={},
                architecture_id=relationship_id,
            )
        )

    if errors:
        return AdaptationResult(
            evaluation=None,
            relationship_map=relationship_map,
            warnings=tuple(warnings),
            errors=tuple(errors),
        )

    model = ArchitectureModel(
        elements=tuple(elements),
        relationships=tuple(relationships),
        views=(),
    )
    report = EvaluationReport(
        workspace=Workspace(
            id=case.payload.case_id,
            name=f"Dataset case {case.payload.case_id}",
            description="",
            model=model,
        ),
        diagnostics=(),
        results=(),
        summary=EvaluationSummary.from_results(()),
        quality_gate=QualityGateResult(
            status=GateStatus.PASS,
            blocking_severities=frozenset(),
            blocking_rule_ids=(),
            fail_on_inconclusive=False,
            reason="Synthetic dataset evaluation context",
        ),
        global_status=GlobalStatus.NOT_APPLICABLE,
        disabled_rule_ids=(),
        structurizr_version=None,
    )
    return AdaptationResult(
        evaluation=report,
        relationship_map=relationship_map,
        warnings=tuple(warnings),
    )


def _unique_root_id(elements: Mapping[str, object]) -> str:
    if _ROOT_SYSTEM_BASE_ID not in elements:
        return _ROOT_SYSTEM_BASE_ID
    index = 1
    while f"{_ROOT_SYSTEM_BASE_ID}{index}" in elements:
        index += 1
    return f"{_ROOT_SYSTEM_BASE_ID}{index}"
