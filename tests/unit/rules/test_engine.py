"""Tests for rule isolation and result identity checks."""

from __future__ import annotations

from architecture_guardian.domain.model import ArchitectureModel
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.engine import RuleEngine
from architecture_guardian.domain.rules.enums import EvaluationStatus, Severity
from architecture_guardian.domain.rules.results import RuleResult
from tests.unit.rules.helpers import definition, map_fixture


def _result(
    rule_definition: RuleDefinition,
    *,
    status: EvaluationStatus = EvaluationStatus.PASS,
    rule_id: str | None = None,
    version: str | None = None,
    severity: Severity | None = None,
) -> RuleResult:
    return RuleResult(
        rule_id=rule_id or rule_definition.id,
        rule_name=rule_definition.name,
        rule_version=version or rule_definition.version,
        status=status,
        severity=severity or rule_definition.severity,
        message="Rule message",
        description=rule_definition.description,
        recommendation=rule_definition.recommendation,
    )


class PassingRule:
    def __init__(self, rule_definition: RuleDefinition) -> None:
        self._definition = rule_definition
        self.calls = 0

    @property
    def definition(self) -> RuleDefinition:
        return self._definition

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        self.calls += 1
        return _result(self._definition)


class RaisingRule:
    def __init__(self, rule_definition: RuleDefinition) -> None:
        self._definition = rule_definition

    @property
    def definition(self) -> RuleDefinition:
        return self._definition

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        raise RuntimeError("boom")


class MismatchedRule:
    def __init__(self, rule_definition: RuleDefinition) -> None:
        self._definition = rule_definition

    @property
    def definition(self) -> RuleDefinition:
        return self._definition

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        return _result(self._definition, rule_id="OTHER-999")


class SeverityMismatchedRule:
    def __init__(self, rule_definition: RuleDefinition) -> None:
        self._definition = rule_definition

    @property
    def definition(self) -> RuleDefinition:
        return self._definition

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        severity = (
            Severity.CRITICAL
            if self._definition.severity is not Severity.CRITICAL
            else Severity.LOW
        )
        return _result(self._definition, severity=severity)


def test_engine_runs_rule_once() -> None:
    model = map_fixture("complete.json")
    rule_definition = definition("descriptions_present", {"element_types": ["CONTAINER"]})
    rule = PassingRule(rule_definition)

    results = RuleEngine().evaluate(model, (rule,))

    assert len(results) == 1
    assert results[0].status is EvaluationStatus.PASS
    assert rule.calls == 1


def test_rule_exception_becomes_error_result() -> None:
    model = map_fixture("complete.json")
    rule_definition = definition("descriptions_present", {"element_types": ["CONTAINER"]})

    results = RuleEngine().evaluate(model, (RaisingRule(rule_definition),))

    assert len(results) == 1
    assert results[0].status is EvaluationStatus.ERROR
    assert results[0].context["error_type"] == "RuntimeError"
    assert results[0].findings[0].subject.value == "RULE"


def test_result_identity_mismatch_becomes_error() -> None:
    model = map_fixture("complete.json")
    rule_definition = definition("descriptions_present", {"element_types": ["CONTAINER"]})

    results = RuleEngine().evaluate(model, (MismatchedRule(rule_definition),))

    assert results[0].status is EvaluationStatus.ERROR
    assert results[0].context["error_type"] == "ResultIdentityMismatch"


def test_result_severity_mismatch_becomes_error() -> None:
    model = map_fixture("complete.json")
    rule_definition = definition(
        "descriptions_present",
        {"element_types": ["CONTAINER"]},
        severity=Severity.MEDIUM,
    )

    results = RuleEngine().evaluate(model, (SeverityMismatchedRule(rule_definition),))

    assert results[0].status is EvaluationStatus.ERROR
    assert results[0].context["error_type"] == "ResultIdentityMismatch"


def test_one_rule_failure_does_not_stop_next_rule() -> None:
    model = map_fixture("complete.json")
    first = definition("descriptions_present", {"element_types": ["CONTAINER"]}, rule_id="TST-001")
    second = definition("descriptions_present", {"element_types": ["CONTAINER"]}, rule_id="TST-002")
    rules = (RaisingRule(first), PassingRule(second))

    results = RuleEngine().evaluate(model, rules)

    assert [result.status for result in results] == [
        EvaluationStatus.ERROR,
        EvaluationStatus.PASS,
    ]
