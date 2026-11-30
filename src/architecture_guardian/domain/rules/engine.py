"""Pure deterministic rule orchestration."""

from __future__ import annotations

from architecture_guardian.domain.model import ArchitectureModel
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.enums import EvaluationStatus, FindingSubject
from architecture_guardian.domain.rules.results import Finding, RuleResult
from architecture_guardian.domain.rules.rule import Rule


class RuleEngine:
    """Run every rule once and isolate rule failures as ERROR results."""

    def evaluate(
        self,
        model: ArchitectureModel,
        rules: tuple[Rule, ...],
    ) -> tuple[RuleResult, ...]:
        results: list[RuleResult] = []
        for rule in rules:
            definition = rule.definition
            try:
                result = rule.evaluate(model)
            except Exception as exc:  # Rule isolation boundary: failures become ERROR results.
                result = _error_result(definition, type(exc).__name__)
            if (
                result.rule_id != definition.id
                or result.rule_version != definition.version
                or result.severity is not definition.severity
            ):
                result = _error_result(definition, "ResultIdentityMismatch")
            results.append(result)
        return tuple(results)


def _error_result(definition: RuleDefinition, error_type: str) -> RuleResult:
    message = "Rule execution failed."
    finding = Finding(
        subject=FindingSubject.RULE,
        subject_id=definition.id,
        message=message,
        context={"error_type": error_type},
    )
    return RuleResult(
        rule_id=definition.id,
        rule_name=definition.name,
        rule_version=definition.version,
        status=EvaluationStatus.ERROR,
        severity=definition.severity,
        message=message,
        description=definition.description,
        recommendation=definition.recommendation,
        findings=(finding,),
        context={"error_type": error_type},
    )
