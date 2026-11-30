"""ARCH-002: configured direct dependencies are forbidden."""

from __future__ import annotations

from architecture_guardian.domain.model import ArchitectureModel
from architecture_guardian.domain.rules.builtin._helpers import (
    LOGICAL_ELEMENT_TYPES,
    build_result,
    origin_context,
    relationship_finding,
    relationships_in_scope,
    selector_from_mapping,
    selector_matches,
)
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.enums import EvaluationStatus
from architecture_guardian.domain.rules.exceptions import RuleEvaluationConfigurationError
from architecture_guardian.domain.rules.parameters import mapping_tuple, relationship_scope
from architecture_guardian.domain.rules.relationship_origin import classify_relationship
from architecture_guardian.domain.rules.results import RuleResult


class ForbiddenDependenciesRule:
    """Detect relationships matching configured source/destination selectors."""

    def __init__(self, definition: RuleDefinition) -> None:
        self._definition = definition

    @property
    def definition(self) -> RuleDefinition:
        return self._definition

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        forbidden = mapping_tuple(self._definition.parameters, "forbidden")
        if not forbidden:
            raise RuleEvaluationConfigurationError("forbidden must not be empty")
        scope = relationship_scope(self._definition.parameters)
        relationships = relationships_in_scope(model, scope)

        findings = []
        applicable_pairs = 0
        for index, item in enumerate(forbidden):
            source_tags, source_names = selector_from_mapping(item.get("source"))
            destination_tags, destination_names = selector_from_mapping(item.get("destination"))
            source_elements = [
                element
                for element in model.elements
                if element.type in LOGICAL_ELEMENT_TYPES
                and selector_matches(element, source_tags, source_names)
            ]
            destination_elements = [
                element
                for element in model.elements
                if element.type in LOGICAL_ELEMENT_TYPES
                and selector_matches(element, destination_tags, destination_names)
            ]
            if not source_elements or not destination_elements:
                continue

            applicable_pairs += 1
            source_ids = {element.id for element in source_elements}
            destination_ids = {element.id for element in destination_elements}
            reason = str(item.get("reason", ""))
            for relationship in relationships:
                if (
                    relationship.source_id in source_ids
                    and relationship.destination_id in destination_ids
                ):
                    origin = classify_relationship(model, relationship)
                    findings.append(
                        relationship_finding(
                            relationship.id,
                            "Forbidden direct dependency detected.",
                            forbidden_index=index,
                            reason=reason,
                            **origin_context(origin),
                        )
                    )

        if applicable_pairs == 0:
            return build_result(
                self._definition,
                EvaluationStatus.NOT_APPLICABLE,
                "No configured forbidden dependency selector matches the model.",
                context={"relationship_scope": scope.value},
            )

        status = EvaluationStatus.FAIL if findings else EvaluationStatus.PASS
        message = (
            f"{len(findings)} forbidden direct dependency(ies) detected."
            if findings
            else "No forbidden direct dependency was detected."
        )
        return build_result(
            self._definition,
            status,
            message,
            findings=tuple(findings),
            context={
                "applicable_pairs": applicable_pairs,
                "relationship_scope": scope.value,
            },
        )
