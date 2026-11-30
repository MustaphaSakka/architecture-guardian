"""Tests for deterministic quality gate calculation."""

from __future__ import annotations

from architecture_guardian.application.services import QualityGateEvaluator
from architecture_guardian.domain.rules.enums import EvaluationStatus, GateStatus, Severity
from architecture_guardian.domain.rules.quality_gate import QualityGatePolicy
from architecture_guardian.domain.rules.results import RuleResult


def _result(
    rule_id: str,
    status: EvaluationStatus,
    severity: Severity,
) -> RuleResult:
    return RuleResult(
        rule_id=rule_id,
        rule_name=f"Rule {rule_id}",
        rule_version="1.0.0",
        status=status,
        severity=severity,
        message="Message",
        description="Description",
        recommendation="Recommendation",
    )


def test_gate_passes_without_blocking_results() -> None:
    result = QualityGateEvaluator().evaluate(
        (_result("LOW-001", EvaluationStatus.FAIL, Severity.LOW),),
        QualityGatePolicy(),
    )

    assert result.status is GateStatus.PASS
    assert result.blocking_rule_ids == ()


def test_critical_failure_blocks() -> None:
    result = QualityGateEvaluator().evaluate(
        (_result("CRIT-001", EvaluationStatus.FAIL, Severity.CRITICAL),),
        QualityGatePolicy(),
    )

    assert result.status is GateStatus.FAIL
    assert result.blocking_rule_ids == ("CRIT-001",)


def test_high_failure_blocks_when_configured() -> None:
    policy = QualityGatePolicy(blocking_severities=frozenset({Severity.CRITICAL, Severity.HIGH}))
    result = QualityGateEvaluator().evaluate(
        (_result("HIGH-001", EvaluationStatus.FAIL, Severity.HIGH),),
        policy,
    )

    assert result.status is GateStatus.FAIL
    assert result.blocking_rule_ids == ("HIGH-001",)


def test_high_failure_does_not_block_by_default() -> None:
    result = QualityGateEvaluator().evaluate(
        (_result("HIGH-001", EvaluationStatus.FAIL, Severity.HIGH),),
        QualityGatePolicy(),
    )

    assert result.status is GateStatus.PASS
    assert result.blocking_rule_ids == ()


def test_inconclusive_is_advisory_by_default() -> None:
    result = QualityGateEvaluator().evaluate(
        (_result("INC-001", EvaluationStatus.INCONCLUSIVE, Severity.HIGH),),
        QualityGatePolicy(),
    )

    assert result.status is GateStatus.PASS


def test_inconclusive_can_block() -> None:
    result = QualityGateEvaluator().evaluate(
        (_result("INC-001", EvaluationStatus.INCONCLUSIVE, Severity.HIGH),),
        QualityGatePolicy(fail_on_inconclusive=True),
    )

    assert result.status is GateStatus.FAIL
    assert result.blocking_rule_ids == ("INC-001",)


def test_error_always_blocks() -> None:
    result = QualityGateEvaluator().evaluate(
        (_result("ERR-001", EvaluationStatus.ERROR, Severity.LOW),),
        QualityGatePolicy(blocking_severities=frozenset()),
    )

    assert result.status is GateStatus.FAIL
    assert result.blocking_rule_ids == ("ERR-001",)


def test_multiple_blocking_results_are_deduplicated() -> None:
    results = (
        _result("A-001", EvaluationStatus.FAIL, Severity.HIGH),
        _result("B-001", EvaluationStatus.FAIL, Severity.HIGH),
        _result("C-001", EvaluationStatus.FAIL, Severity.MEDIUM),
    )
    policy = QualityGatePolicy(blocking_severities=frozenset({Severity.CRITICAL, Severity.HIGH}))

    gate = QualityGateEvaluator().evaluate(results, policy)

    assert gate.status is GateStatus.FAIL
    assert gate.blocking_rule_ids == ("A-001", "B-001")
