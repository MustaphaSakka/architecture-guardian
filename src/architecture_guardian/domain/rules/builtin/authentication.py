"""SEC-001: API elements must declare an accepted authentication mechanism."""

from __future__ import annotations

from architecture_guardian.domain.model import ArchitectureModel
from architecture_guardian.domain.rules.builtin._helpers import (
    build_result,
    element_finding,
    elements_with_tags,
    normalize_token,
)
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.enums import EvaluationStatus
from architecture_guardian.domain.rules.parameters import string_tuple, string_value
from architecture_guardian.domain.rules.results import RuleResult


class AuthenticationDeclaredRule:
    """Check the declared authentication property on tagged API elements."""

    def __init__(self, definition: RuleDefinition) -> None:
        self._definition = definition

    @property
    def definition(self) -> RuleDefinition:
        return self._definition

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        parameters = self._definition.parameters
        api_tags = string_tuple(parameters, "api_tags")
        property_name = string_value(parameters, "authentication_property")
        accepted = string_tuple(parameters, "accepted_mechanisms")
        api_elements = elements_with_tags(model, api_tags)
        if not api_elements:
            return build_result(
                self._definition,
                EvaluationStatus.NOT_APPLICABLE,
                "No API element matches the configured tags.",
                context={"api_tags": ",".join(api_tags)},
            )

        accepted_normalized = {normalize_token(mechanism) for mechanism in accepted}
        findings = []
        for element in api_elements:
            value = element.properties.get(property_name, "").strip()
            if not value:
                findings.append(
                    element_finding(
                        element.id,
                        "Authentication mechanism is not declared.",
                        property=property_name,
                    )
                )
            elif accepted_normalized and normalize_token(value) not in accepted_normalized:
                findings.append(
                    element_finding(
                        element.id,
                        "Declared authentication mechanism is not accepted.",
                        property=property_name,
                        mechanism=value,
                    )
                )

        status = EvaluationStatus.FAIL if findings else EvaluationStatus.PASS
        message = (
            f"{len(findings)} API element(s) do not declare an accepted authentication mechanism."
            if findings
            else "All API elements declare an accepted authentication mechanism."
        )
        return build_result(
            self._definition,
            status,
            message,
            findings=tuple(findings),
            context={"evaluated_elements": len(api_elements)},
        )
