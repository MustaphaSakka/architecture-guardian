"""DOC-001: in-scope elements and relationships should have descriptions."""

from __future__ import annotations

from architecture_guardian.domain.model import ArchitectureModel
from architecture_guardian.domain.rules.builtin._helpers import (
    build_result,
    element_finding,
    elements_of_types,
    relationship_finding,
    relationships_in_scope,
)
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.enums import EvaluationStatus
from architecture_guardian.domain.rules.parameters import (
    bool_value,
    element_type_tuple,
    relationship_scope,
)
from architecture_guardian.domain.rules.results import RuleResult


class DescriptionsPresentRule:
    """Check that descriptions are present on configured subjects."""

    def __init__(self, definition: RuleDefinition) -> None:
        self._definition = definition

    @property
    def definition(self) -> RuleDefinition:
        return self._definition

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        parameters = self._definition.parameters
        element_types = element_type_tuple(parameters, "element_types")
        include_relationships = bool_value(parameters, "include_relationships", default=True)
        scope = relationship_scope(parameters)

        elements = elements_of_types(model, element_types)
        relationships = relationships_in_scope(model, scope) if include_relationships else ()
        if not elements and not relationships:
            return build_result(
                self._definition,
                EvaluationStatus.NOT_APPLICABLE,
                "No element or relationship is in scope.",
            )

        findings = []
        for element in elements:
            if not element.description.strip():
                findings.append(
                    element_finding(
                        element.id,
                        "Element description is missing.",
                    )
                )
        for relationship in relationships:
            if not relationship.description.strip():
                findings.append(
                    relationship_finding(
                        relationship.id,
                        "Relationship description is missing.",
                    )
                )

        status = EvaluationStatus.FAIL if findings else EvaluationStatus.PASS
        message = (
            f"{len(findings)} description(s) are missing."
            if findings
            else "All in-scope descriptions are present."
        )
        return build_result(
            self._definition,
            status,
            message,
            findings=tuple(findings),
            context={
                "evaluated_elements": len(elements),
                "evaluated_relationships": len(relationships),
                "relationship_scope": scope.value,
            },
        )
