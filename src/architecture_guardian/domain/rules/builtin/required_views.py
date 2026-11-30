"""ARCH-001: mandatory C4 views must be present."""

from __future__ import annotations

from architecture_guardian.domain.model import ArchitectureModel
from architecture_guardian.domain.rules.builtin._helpers import (
    architecture_finding,
    build_result,
)
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.enums import EvaluationStatus
from architecture_guardian.domain.rules.exceptions import RuleEvaluationConfigurationError
from architecture_guardian.domain.rules.parameters import view_type_tuple
from architecture_guardian.domain.rules.results import RuleResult


class RequiredViewsRule:
    """Check that all configured C4 view types exist."""

    def __init__(self, definition: RuleDefinition) -> None:
        self._definition = definition

    @property
    def definition(self) -> RuleDefinition:
        return self._definition

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        required = view_type_tuple(self._definition.parameters, "required_views")
        if not required:
            raise RuleEvaluationConfigurationError("required_views must not be empty")

        present = {view.type for view in model.views}
        missing = [view_type for view_type in required if view_type not in present]
        findings = tuple(
            architecture_finding(
                "Required C4 view is missing.",
                view_type=view_type.value,
            )
            for view_type in missing
        )
        status = EvaluationStatus.FAIL if findings else EvaluationStatus.PASS
        message = (
            f"{len(missing)} required C4 view(s) are missing."
            if missing
            else "All required C4 views are present."
        )
        return build_result(
            self._definition,
            status,
            message,
            findings=findings,
            context={
                "required_views": ",".join(view_type.value for view_type in required),
                "present_views": ",".join(sorted(view_type.value for view_type in present)),
            },
        )
