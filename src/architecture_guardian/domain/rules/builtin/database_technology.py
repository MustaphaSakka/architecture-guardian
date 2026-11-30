"""DB-001: database technologies must be part of an allowed list."""

from __future__ import annotations

from architecture_guardian.domain.model import ArchitectureModel
from architecture_guardian.domain.rules.builtin._helpers import (
    build_result,
    element_finding,
    elements_with_tags,
    technology_matches,
)
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.enums import EvaluationStatus
from architecture_guardian.domain.rules.parameters import string_tuple
from architecture_guardian.domain.rules.results import RuleResult


class AllowedDatabaseTechnologyRule:
    """Check database element technologies against an allowed list."""

    def __init__(self, definition: RuleDefinition) -> None:
        self._definition = definition

    @property
    def definition(self) -> RuleDefinition:
        return self._definition

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        parameters = self._definition.parameters
        database_tags = string_tuple(parameters, "database_tags")
        allowed = string_tuple(parameters, "allowed_technologies")
        databases = elements_with_tags(model, database_tags)
        if not databases:
            return build_result(
                self._definition,
                EvaluationStatus.NOT_APPLICABLE,
                "No database element matches the configured tags.",
                context={"database_tags": ",".join(database_tags)},
            )

        missing = []
        unsupported = []
        for element in databases:
            technology = element.technology.strip()
            if not technology:
                missing.append(
                    element_finding(
                        element.id,
                        "Database technology is not declared.",
                        issue="missing_technology",
                    )
                )
            elif not technology_matches(technology, allowed):
                unsupported.append(
                    element_finding(
                        element.id,
                        "Database technology is not allowed.",
                        issue="unsupported_technology",
                        technology=technology,
                    )
                )

        if unsupported:
            status = EvaluationStatus.FAIL
            message = f"{len(unsupported)} database(s) use an unsupported technology."
        elif missing:
            status = EvaluationStatus.INCONCLUSIVE
            message = f"{len(missing)} database(s) do not declare a technology."
        else:
            status = EvaluationStatus.PASS
            message = "All databases use an allowed technology."

        return build_result(
            self._definition,
            status,
            message,
            findings=tuple(missing + unsupported),
            context={
                "evaluated_elements": len(databases),
                "missing_technology": len(missing),
                "unsupported_technology": len(unsupported),
            },
        )
