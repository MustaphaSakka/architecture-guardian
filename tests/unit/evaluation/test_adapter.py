"""Tests for the dataset-to-EvaluationReport adapter."""

from __future__ import annotations

from architecture_guardian.domain.model import ElementType
from architecture_guardian.evaluation.adapter import adapt_case
from architecture_guardian.evaluation.models import SyntheticElement, SyntheticRelationship
from tests.unit.evaluation.helpers import make_case


def test_maps_domain_types_and_synthetic_parent() -> None:
    case = make_case(
        elements=[
            SyntheticElement(id="user", name="Utilisateur", type="Person"),
            SyntheticElement(id="system", name="Système", type="Software System"),
            SyntheticElement(id="api", name="API", type="Container"),
            SyntheticElement(id="db", name="Base", type="Database"),
        ],
        relationships=[
            SyntheticRelationship(source="api", destination="db", description="Lit"),
        ],
    )

    adaptation = adapt_case(case)

    assert adaptation.errors == ()
    assert adaptation.evaluation is not None
    elements = {element.id: element for element in adaptation.evaluation.workspace.model.elements}
    assert elements["user"].type is ElementType.PERSON
    assert elements["system"].type is ElementType.SOFTWARE_SYSTEM
    assert elements["api"].type is ElementType.CONTAINER
    assert elements["db"].type is ElementType.CONTAINER
    assert elements["db"].technology == "Database"
    assert elements["api"].parent_id == "__dataset_root__"
    assert elements["db"].parent_id == "__dataset_root__"
    assert elements["__dataset_root__"].type is ElementType.SOFTWARE_SYSTEM


def test_relationship_descriptions_can_be_omitted_without_changing_structure() -> None:
    case = make_case()

    included = adapt_case(case, include_relationship_descriptions=True)
    omitted = adapt_case(case, include_relationship_descriptions=False)

    assert included.evaluation is not None
    assert omitted.evaluation is not None
    included_relationships = included.evaluation.workspace.model.relationships
    omitted_relationships = omitted.evaluation.workspace.model.relationships
    assert included_relationships[0].description == "Accès direct aux données"
    assert omitted_relationships[0].description == ""
    assert included_relationships[0].source_id == omitted_relationships[0].source_id
    assert included_relationships[0].destination_id == (omitted_relationships[0].destination_id)


def test_does_not_leak_case_description_or_expected_output() -> None:
    expected_title = "Dépendance à un fournisseur externe unique"
    case = make_case(
        case_id="M4-009",
        scenario="external_single_dependency",
        description="Le traitement dépend d'un fournisseur externe unique.",
        elements=[
            SyntheticElement(id="orders", name="Service Commandes", type="Container"),
            SyntheticElement(
                id="provider",
                name="Fournisseur",
                type="Software System",
            ),
        ],
        relationships=[
            SyntheticRelationship(
                source="orders",
                destination="provider",
                description="Effectue les paiements",
            )
        ],
        expected_risks=[],
        category="external_single_dependency",
    )
    case.expected.expected_severity = "NONE"
    case.expected.expected_risk_count = 0
    case.expected.expected_risks = []
    # expected_title is intentionally absent from the synthetic architecture.

    adaptation = adapt_case(case)

    assert adaptation.evaluation is not None
    workspace = adaptation.evaluation.workspace
    assert workspace.name == "Dataset case M4-009"
    assert workspace.description == ""
    assert workspace.description != case.payload.description
    assert case.payload.scenario not in workspace.name
    serialized = " ".join(
        [
            workspace.name,
            workspace.description,
            *[element.name for element in workspace.model.elements],
            *[element.description for element in workspace.model.elements],
            *[relationship.description for relationship in workspace.model.relationships],
        ]
    )
    assert expected_title not in serialized
    assert case.payload.description not in serialized


def test_unknown_relationship_endpoint_marks_case_invalid() -> None:
    case = make_case(
        elements=[SyntheticElement(id="core", name="Core", type="Container")],
        relationships=[
            SyntheticRelationship(source="core", destination="missing", description="Gère")
        ],
    )

    adaptation = adapt_case(case)

    assert adaptation.evaluation is None
    assert any(
        error.startswith("DATASET_UNKNOWN_RELATIONSHIP_DESTINATION") for error in adaptation.errors
    )


def test_unsupported_element_type_is_rejected() -> None:
    case = make_case(
        elements=[SyntheticElement(id="x", name="X", type="Queue")],
        relationships=[],
    )

    adaptation = adapt_case(case)

    assert adaptation.evaluation is None
    assert any(error.startswith("DATASET_UNSUPPORTED_ELEMENT_TYPE") for error in adaptation.errors)


def test_duplicate_element_id_is_rejected() -> None:
    case = make_case(
        elements=[
            SyntheticElement(id="x", name="X", type="Software System"),
            SyntheticElement(id="x", name="Y", type="Software System"),
        ],
        relationships=[],
    )

    adaptation = adapt_case(case)

    assert adaptation.evaluation is None
    assert any(error.startswith("DATASET_DUPLICATE_ELEMENT_ID") for error in adaptation.errors)


def test_component_without_parent_is_rejected() -> None:
    case = make_case(
        elements=[SyntheticElement(id="component", name="Composant", type="Component")],
        relationships=[],
    )

    adaptation = adapt_case(case)

    assert adaptation.evaluation is None
    assert "DATASET_COMPONENT_WITHOUT_PARENT:component" in adaptation.errors


def test_empty_architecture_is_rejected() -> None:
    case = make_case(elements=[], relationships=[])

    adaptation = adapt_case(case)

    assert adaptation.evaluation is None
    assert "DATASET_EMPTY_ARCHITECTURE" in adaptation.errors
