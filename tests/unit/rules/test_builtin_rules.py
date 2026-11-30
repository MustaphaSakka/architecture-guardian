"""Behavior tests for the built-in deterministic rules."""

from __future__ import annotations

from architecture_guardian.domain.model import (
    ArchitectureModel,
    ElementType,
    ViewType,
)
from architecture_guardian.domain.rules.builtin.architecture_ids import (
    ArchitectureIdsPresentRule,
)
from architecture_guardian.domain.rules.builtin.authentication import (
    AuthenticationDeclaredRule,
)
from architecture_guardian.domain.rules.builtin.database_technology import (
    AllowedDatabaseTechnologyRule,
)
from architecture_guardian.domain.rules.builtin.descriptions import (
    DescriptionsPresentRule,
)
from architecture_guardian.domain.rules.builtin.forbidden_dependencies import (
    ForbiddenDependenciesRule,
)
from architecture_guardian.domain.rules.builtin.relationship_protocols import (
    AllowedRelationshipProtocolsRule,
)
from architecture_guardian.domain.rules.builtin.required_views import RequiredViewsRule
from architecture_guardian.domain.rules.builtin.technologies import (
    TechnologiesPresentRule,
)
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.enums import EvaluationStatus, Severity
from architecture_guardian.domain.rules.relationship_origin import (
    RelationshipOrigin,
    classify_relationship,
)
from tests.unit.rules.helpers import (
    definition,
    element,
    map_fixture,
    model,
    relationship,
    view,
)


def _base_model(
    *,
    source_tags: tuple[str, ...] = (),
    destination_tags: tuple[str, ...] = (),
    source_technology: str = "Vue.js",
    destination_technology: str = "PostgreSQL",
    source_properties: dict[str, str] | None = None,
    destination_properties: dict[str, str] | None = None,
    relation_technology: str = "HTTPS",
    relation_properties: dict[str, str] | None = None,
    relation_description: str = "Relationship description",
    relation_architecture_id: str | None = "rel-1",
    linked_relationship_id: str | None = None,
    include_views: bool = True,
    include_relationship: bool = True,
    source_architecture_id: str | None = "container-source",
    destination_architecture_id: str | None = "container-destination",
) -> ArchitectureModel:
    system = element(
        "sys",
        ElementType.SOFTWARE_SYSTEM,
        "System",
        architecture_id="system-1",
    )
    source = element(
        "src",
        ElementType.CONTAINER,
        "Source",
        parent_id="sys",
        technology=source_technology,
        tags=source_tags,
        properties=source_properties,
        architecture_id=source_architecture_id,
    )
    destination = element(
        "dst",
        ElementType.CONTAINER,
        "Destination",
        parent_id="sys",
        technology=destination_technology,
        tags=destination_tags,
        properties=destination_properties,
        architecture_id=destination_architecture_id,
    )
    relation = relationship(
        "rel",
        "src",
        "dst",
        technology=relation_technology,
        properties=relation_properties
        if relation_properties is not None
        else {"protocol": relation_technology},
        description=relation_description,
        architecture_id=relation_architecture_id,
        linked_relationship_id=linked_relationship_id,
    )
    views = (
        (
            view("Context", ViewType.SYSTEM_CONTEXT, element_ids=("sys", "src", "dst")),
            view(
                "Containers",
                ViewType.CONTAINER,
                element_ids=("sys", "src", "dst"),
                relationship_ids=("rel",) if include_relationship else (),
            ),
        )
        if include_views
        else ()
    )
    return model(
        (system, source, destination),
        (relation,) if include_relationship else (),
        views,
    )


def _sec_definition() -> RuleDefinition:
    return definition(
        "authentication_declared",
        {
            "api_tags": ["api"],
            "authentication_property": "security.authentication",
            "accepted_mechanisms": ["OIDC"],
        },
        severity=Severity.HIGH,
    )


def _db_definition() -> RuleDefinition:
    return definition(
        "allowed_database_technology",
        {
            "database_tags": ["database"],
            "allowed_technologies": ["PostgreSQL", "MariaDB"],
        },
        severity=Severity.HIGH,
    )


def _api_definition(scope: str = "EXPLICIT") -> RuleDefinition:
    return definition(
        "allowed_relationship_protocols",
        {
            "source_types": ["CONTAINER"],
            "destination_types": ["CONTAINER"],
            "allowed_protocols": ["HTTPS", "GRPC", "AMQP", "JDBC"],
            "protocol_property": "protocol",
            "relationship_scope": scope,
        },
        severity=Severity.MEDIUM,
    )


def test_sec_001_pass_fail_and_not_applicable() -> None:
    passing = _base_model(
        source_tags=("api",),
        source_properties={"security.authentication": "OIDC"},
    )
    failing = _base_model(source_tags=("api",))
    not_applicable = _base_model()

    assert (
        AuthenticationDeclaredRule(_sec_definition()).evaluate(passing).status
        is EvaluationStatus.PASS
    )
    assert (
        AuthenticationDeclaredRule(_sec_definition()).evaluate(failing).status
        is EvaluationStatus.FAIL
    )
    assert (
        AuthenticationDeclaredRule(_sec_definition()).evaluate(not_applicable).status
        is EvaluationStatus.NOT_APPLICABLE
    )


def test_db_001_pass_fail_inconclusive_and_not_applicable() -> None:
    passing = _base_model(destination_tags=("database",))
    failing = _base_model(
        destination_tags=("database",),
        destination_technology="MySQL 8",
    )
    inconclusive = _base_model(
        destination_tags=("database",),
        destination_technology="",
    )
    not_applicable = _base_model()

    rule = AllowedDatabaseTechnologyRule(_db_definition())
    assert rule.evaluate(passing).status is EvaluationStatus.PASS
    assert rule.evaluate(failing).status is EvaluationStatus.FAIL
    assert rule.evaluate(inconclusive).status is EvaluationStatus.INCONCLUSIVE
    assert rule.evaluate(not_applicable).status is EvaluationStatus.NOT_APPLICABLE


def test_api_001_pass_fail_inconclusive_and_not_applicable() -> None:
    passing = _base_model(relation_technology="HTTPS")
    failing = _base_model(relation_technology="HTTP")
    inconclusive = _base_model(relation_properties={}, relation_technology="")
    not_applicable = model(
        (
            element("person", ElementType.PERSON, "Person", architecture_id="person-1"),
            element("sys", ElementType.SOFTWARE_SYSTEM, "System", architecture_id="system-1"),
        ),
        (),
        (),
    )

    rule = AllowedRelationshipProtocolsRule(_api_definition())
    assert rule.evaluate(passing).status is EvaluationStatus.PASS
    assert rule.evaluate(failing).status is EvaluationStatus.FAIL
    assert rule.evaluate(inconclusive).status is EvaluationStatus.INCONCLUSIVE
    assert rule.evaluate(not_applicable).status is EvaluationStatus.NOT_APPLICABLE


def test_arch_001_pass_and_fail() -> None:
    rule = RequiredViewsRule(
        definition("required_views", {"required_views": ["SYSTEM_CONTEXT", "CONTAINER"]})
    )

    assert rule.evaluate(_base_model()).status is EvaluationStatus.PASS
    assert rule.evaluate(_base_model(include_views=False)).status is EvaluationStatus.FAIL


def test_arch_002_pass_fail_and_not_applicable() -> None:
    rule_definition = definition(
        "forbidden_dependencies",
        {
            "relationship_scope": "EXPLICIT",
            "forbidden": [
                {
                    "source": {"tags": ["frontend"]},
                    "destination": {"tags": ["database"]},
                    "reason": "No direct access.",
                }
            ],
        },
        severity=Severity.HIGH,
    )
    rule = ForbiddenDependenciesRule(rule_definition)

    passing = _base_model(
        source_tags=("frontend",),
        destination_tags=("database",),
        include_relationship=False,
    )
    failing = _base_model(
        source_tags=("frontend",),
        destination_tags=("database",),
    )
    # The same model is passing only when the forbidden relation is implicit and
    # the rule targets explicit relationships.
    implied = _base_model(
        source_tags=("frontend",),
        destination_tags=("database",),
        relation_technology="",
        relation_properties={},
        relation_description="",
        linked_relationship_id="logical-rel",
    )
    not_applicable = _base_model()

    assert rule.evaluate(passing).status is EvaluationStatus.PASS
    assert rule.evaluate(failing).status is EvaluationStatus.FAIL
    assert rule.evaluate(implied).status is EvaluationStatus.PASS
    assert rule.evaluate(not_applicable).status is EvaluationStatus.NOT_APPLICABLE


def test_arch_002_can_target_implicit_relationships() -> None:
    rule = ForbiddenDependenciesRule(
        definition(
            "forbidden_dependencies",
            {
                "relationship_scope": "IMPLICIT",
                "forbidden": [
                    {
                        "source": {"tags": ["frontend"]},
                        "destination": {"tags": ["database"]},
                    }
                ],
            },
            severity=Severity.HIGH,
        )
    )
    implied = _base_model(
        source_tags=("frontend",),
        destination_tags=("database",),
        relation_technology="",
        relation_properties={},
        relation_description="",
        linked_relationship_id="logical-rel",
    )

    result = rule.evaluate(implied)

    assert result.status is EvaluationStatus.FAIL
    assert result.relationship_ids == ("rel",)
    assert result.findings[0].context["relationship_origin"] == "IMPLIED"


def test_arch_003_pass_fail_and_not_applicable() -> None:
    rule = ArchitectureIdsPresentRule(
        definition(
            "architecture_ids_present",
            {
                "include_elements": True,
                "include_relationships": True,
                "relationship_scope": "EXPLICIT",
            },
            severity=Severity.LOW,
        )
    )

    assert rule.evaluate(_base_model()).status is EvaluationStatus.PASS
    missing = _base_model(
        source_architecture_id=None,
        destination_architecture_id=None,
        relation_architecture_id=None,
    )
    assert rule.evaluate(missing).status is EvaluationStatus.FAIL
    assert rule.evaluate(model((), (), ())).status is EvaluationStatus.NOT_APPLICABLE


def test_doc_001_pass_fail_and_not_applicable() -> None:
    rule = DescriptionsPresentRule(
        definition(
            "descriptions_present",
            {
                "element_types": ["PERSON", "SOFTWARE_SYSTEM", "CONTAINER", "COMPONENT"],
                "include_relationships": True,
                "relationship_scope": "EXPLICIT",
            },
            severity=Severity.LOW,
        )
    )
    assert rule.evaluate(_base_model()).status is EvaluationStatus.PASS
    missing = _base_model(relation_description="")
    assert rule.evaluate(missing).status is EvaluationStatus.FAIL
    assert rule.evaluate(model((), (), ())).status is EvaluationStatus.NOT_APPLICABLE


def test_tech_001_pass_fail_and_not_applicable() -> None:
    rule = TechnologiesPresentRule(
        definition(
            "technologies_present",
            {"element_types": ["CONTAINER", "COMPONENT"]},
            severity=Severity.LOW,
        )
    )
    assert rule.evaluate(_base_model()).status is EvaluationStatus.PASS
    missing = _base_model(source_technology="")
    assert rule.evaluate(missing).status is EvaluationStatus.FAIL
    assert rule.evaluate(model((), (), ())).status is EvaluationStatus.NOT_APPLICABLE


def test_relationship_origin_classification() -> None:
    model_with_implied = _base_model(
        linked_relationship_id="logical-rel",
        relation_technology="",
        relation_properties={},
    )
    implied = model_with_implied.relationship("rel")
    assert classify_relationship(model_with_implied, implied) is RelationshipOrigin.IMPLIED

    explicit_model = _base_model()
    explicit = explicit_model.relationship("rel")
    assert classify_relationship(explicit_model, explicit) is RelationshipOrigin.EXPLICIT

    deployment_model = map_fixture("deployment.json")
    deployment_relationship = next(
        relationship
        for relationship in deployment_model.relationships
        if relationship.linked_relationship_id is not None
        and deployment_model.element(relationship.source_id).type is ElementType.CONTAINER_INSTANCE
    )
    assert (
        classify_relationship(deployment_model, deployment_relationship)
        is RelationshipOrigin.DEPLOYMENT
    )
