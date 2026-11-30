"""TECH-001: in-scope elements should declare a technology."""

from __future__ import annotations

from architecture_guardian.domain.model import ArchitectureModel
from architecture_guardian.domain.rules.builtin._helpers import (
    build_result,
    element_finding,
    elements_of_types,
)
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.enums import EvaluationStatus
from architecture_guardian.domain.rules.parameters import element_type_tuple
from architecture_guardian.domain.rules.results import RuleResult


class TechnologiesPresentRule:
    """Check that configured element types declare a technology."""

    def __init__(self, definition: RuleDefinition) -> None:
        self._definition = definition

    @property
    def definition(self) -> RuleDefinition:
        return self._definition

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        element_types = element_type_tuple(self._definition.parameters, "element_types")
        elements = elements_of_types(model, element_types)
        if not elements:
            return build_result(
                self._definition,
                EvaluationStatus.NOT_APPLICABLE,
                "No element matches the configured element types.",
                context={
                    "element_types": ",".join(element_type.value for element_type in element_types)
                },
            )

        findings = tuple(
            element_finding(
                element.id,
                "Element technology is missing.",
            )
            for element in elements
            if not element.technology.strip()
        )
        status = EvaluationStatus.FAIL if findings else EvaluationStatus.PASS
        message = (
            f"{len(findings)} element(s) do not declare a technology."
            if findings
            else "All in-scope elements declare a technology."
        )
        return build_result(
            self._definition,
            status,
            message,
            findings=findings,
            context={"evaluated_elements": len(elements)},
        )
