"""ARCH-003: logical elements and explicit relationships declare architecture.id."""

from __future__ import annotations

from architecture_guardian.domain.model import ArchitectureModel
from architecture_guardian.domain.rules.builtin._helpers import (
    LOGICAL_ELEMENT_TYPES,
    build_result,
    element_finding,
    relationship_finding,
    relationships_in_scope,
)
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.enums import EvaluationStatus
from architecture_guardian.domain.rules.parameters import bool_value, relationship_scope
from architecture_guardian.domain.rules.results import RuleResult


class ArchitectureIdsPresentRule:
    """Check the optional stable architecture identifier."""

    def __init__(self, definition: RuleDefinition) -> None:
        self._definition = definition

    @property
    def definition(self) -> RuleDefinition:
        return self._definition

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        parameters = self._definition.parameters
        include_elements = bool_value(parameters, "include_elements", default=True)
        include_relationships = bool_value(parameters, "include_relationships", default=True)
        scope = relationship_scope(parameters)

        elements = (
            tuple(element for element in model.elements if element.type in LOGICAL_ELEMENT_TYPES)
            if include_elements
            else ()
        )
        relationships = relationships_in_scope(model, scope) if include_relationships else ()
        if not elements and not relationships:
            return build_result(
                self._definition,
                EvaluationStatus.NOT_APPLICABLE,
                "No element or relationship is in scope.",
            )

        findings = []
        for element in elements:
            if not element.architecture_id:
                findings.append(
                    element_finding(
                        element.id,
                        "architecture.id is not declared on the element.",
                    )
                )
        for relationship in relationships:
            if not relationship.architecture_id:
                findings.append(
                    relationship_finding(
                        relationship.id,
                        "architecture.id is not declared on the relationship.",
                    )
                )

        status = EvaluationStatus.FAIL if findings else EvaluationStatus.PASS
        message = (
            f"{len(findings)} architecture identifier(s) are missing."
            if findings
            else "All in-scope architecture identifiers are declared."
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
