"""Deterministic quality gate calculation."""

from __future__ import annotations

from architecture_guardian.domain.rules.enums import EvaluationStatus, GateStatus
from architecture_guardian.domain.rules.quality_gate import (
    QualityGatePolicy,
    QualityGateResult,
)
from architecture_guardian.domain.rules.results import RuleResult


class QualityGateEvaluator:
    """Apply a blocking policy to rule results."""

    def evaluate(
        self,
        results: tuple[RuleResult, ...],
        policy: QualityGatePolicy,
    ) -> QualityGateResult:
        blocking = tuple(
            result
            for result in results
            if result.status is EvaluationStatus.ERROR
            or (
                result.status is EvaluationStatus.FAIL
                and result.severity in policy.blocking_severities
            )
            or (policy.fail_on_inconclusive and result.status is EvaluationStatus.INCONCLUSIVE)
        )
        status = GateStatus.FAIL if blocking else GateStatus.PASS
        blocking_rule_ids = tuple(dict.fromkeys(result.rule_id for result in blocking))
        if blocking:
            reason = f"{len(blocking)} blocking result(s): " + ", ".join(blocking_rule_ids)
        else:
            reason = "No blocking result."
        return QualityGateResult(
            status=status,
            blocking_severities=policy.blocking_severities,
            blocking_rule_ids=blocking_rule_ids,
            fail_on_inconclusive=policy.fail_on_inconclusive,
            reason=reason,
        )
