"""Tests for deterministic matching and evaluation metrics."""

from __future__ import annotations

from dataclasses import replace

import pytest

from architecture_guardian.domain.analysis import ArchitectureRisk, RiskSeverity
from architecture_guardian.evaluation.evaluators import (
    CaseMetrics,
    MatchedPair,
    aggregate_metrics,
    match_case,
    score_case,
)
from architecture_guardian.evaluation.models import (
    CaseResult,
    CaseStatus,
    DatasetCase,
    ExpectedRisk,
    SyntheticElement,
)
from tests.unit.evaluation.helpers import make_case, make_report, make_result


def _metrics_for_default_case() -> tuple[
    DatasetCase,
    CaseResult,
    tuple[MatchedPair, ...],
    CaseMetrics,
]:
    case = make_case()
    result = make_result(report=make_report())
    pairs = match_case(case, result)
    return case, result, pairs, score_case(case, result, pairs)


def test_matches_expected_risk_and_metrics_are_perfect() -> None:
    _case, _result, pairs, metrics = _metrics_for_default_case()

    assert len(pairs) == 1
    assert metrics.completed is True
    assert metrics.expected_count == 1
    assert metrics.actual_count == 1
    assert metrics.matched_count == 1
    assert metrics.severity_correct == 1
    assert metrics.grounded_matched == 1
    assert metrics.false_discovery_count == 0

    names = {metric.name: metric.value for metric in metrics.item_metrics()}
    assert names["case_completed"] == 1.0
    assert names["risk_detection_rate"] == 1.0
    assert names["severity_accuracy"] == 1.0
    assert names["evidence_grounding"] == 1.0
    assert names["false_discovery_rate"] == 0.0
    assert "recommendation_quality" not in names


def test_matches_paraphrased_risk() -> None:
    case = make_case(
        case_id="M4-005",
        scenario="missing_authentication",
        elements=[SyntheticElement(id="portal", name="Portail Public", type="Software System")],
        relationships=[],
        expected_risks=[
            ExpectedRisk(
                title="Authentification non documentée",
                category="security",
                evidence="Aucun composant d'authentification",
                severity="MEDIUM",
                recommendation="Décrire l'authentification.",
            )
        ],
        category="missing_authentication",
    )
    result = make_result(
        report=make_report(
            title="Authentification absente",
            severity=RiskSeverity.MEDIUM,
            element_ids=("portal",),
        )
    )

    pairs = match_case(case, result)

    assert len(pairs) == 1


def test_severity_mismatch_is_counted_as_incorrect() -> None:
    case = make_case()
    result = make_result(report=make_report(severity=RiskSeverity.LOW))
    pairs = match_case(case, result)

    metrics = score_case(case, result, pairs)

    assert metrics.matched_count == 1
    assert metrics.severity_correct == 0
    assert {m.name: m.value for m in metrics.item_metrics()}["severity_accuracy"] == 0.0


def test_ungrounded_risk_has_zero_evidence_grounding() -> None:
    case = make_case()
    result = make_result(report=make_report(grounded=False))
    pairs = match_case(case, result)

    metrics = score_case(case, result, pairs)

    assert metrics.grounded_matched == 0
    assert {m.name: m.value for m in metrics.item_metrics()}["evidence_grounding"] == 0.0


def test_unmatched_actual_risk_increases_false_discovery_rate() -> None:
    case = make_case()
    base = make_report()
    extra = ArchitectureRisk(
        id="RISK-999",
        title="Risque non attendu",
        description="Sans rapport avec le cas.",
        severity=RiskSeverity.LOW,
        confidence=0.5,
        recommendation="Aucune.",
        affected_element_ids=("portal",),
        grounded=True,
    )
    result = make_result(report=replace(base, risks=(*base.risks, extra)))
    pairs = match_case(case, result)

    metrics = score_case(case, result, pairs)

    assert metrics.matched_count == 1
    assert metrics.false_discovery_count == 1
    assert {m.name: m.value for m in metrics.item_metrics()}["false_discovery_rate"] == 0.5


def test_zero_expected_and_zero_actual_omits_undefined_metrics() -> None:
    case = make_case(expected_risks=[])
    case.expected.expected_severity = "NONE"
    case.expected.expected_risk_count = 0
    result = make_result(report=replace(make_report(), risks=()))

    metrics = score_case(case, result, match_case(case, result))
    names = {metric.name: metric.value for metric in metrics.item_metrics()}

    assert names == {"case_completed": 1.0}


def test_zero_expected_with_actual_risk_reports_false_discovery() -> None:
    case = make_case(expected_risks=[])
    case.expected.expected_severity = "NONE"
    case.expected.expected_risk_count = 0
    result = make_result(report=make_report())

    metrics = score_case(case, result, match_case(case, result))
    names = {metric.name: metric.value for metric in metrics.item_metrics()}

    assert names["false_discovery_rate"] == 1.0
    assert "risk_detection_rate" not in names


def test_expected_risk_without_actual_risk_has_zero_detection() -> None:
    case = make_case()
    result = make_result(report=replace(make_report(), risks=()))

    metrics = score_case(case, result, match_case(case, result))
    names = {metric.name: metric.value for metric in metrics.item_metrics()}

    assert names["risk_detection_rate"] == 0.0
    assert "severity_accuracy" not in names
    assert "evidence_grounding" not in names


def test_non_completed_case_only_reports_completion() -> None:
    case = make_case()
    result = make_result(status=CaseStatus.FAILED)

    metrics = score_case(case, result, match_case(case, result))

    assert [metric.name for metric in metrics.item_metrics()] == ["case_completed"]
    assert metrics.completed is False


def test_aggregate_excludes_non_completed_cases_from_quality_denominators() -> None:
    case = make_case()
    completed = score_case(
        case,
        make_result(report=make_report()),
        match_case(case, make_result(report=make_report())),
    )
    failed = score_case(case, make_result(status=CaseStatus.FAILED), ())

    run = aggregate_metrics([completed, failed])

    assert run.total_cases == 2
    assert run.completed_cases == 1
    assert run.completion_rate == 0.5
    assert run.expected_count == 1
    assert run.matched_count == 1
    assert run.risk_detection_rate == 1.0
    assert run.total_cases - run.completed_cases == 1


def test_one_to_one_matching_does_not_double_count() -> None:
    case = make_case(
        expected_risks=[
            ExpectedRisk(
                title="Accès direct du portail à la base de données",
                category="architecture",
                evidence="portal -> database",
                severity="HIGH",
                recommendation="Introduire une API.",
            ),
            ExpectedRisk(
                title="Risque totalement différent et absent",
                category="other",
                evidence="unknown",
                severity="LOW",
                recommendation="Aucune.",
            ),
        ]
    )
    case.expected.expected_risk_count = 2
    result = make_result(report=make_report())

    pairs = match_case(case, result)
    metrics = score_case(case, result, pairs)
    names = {metric.name: metric.value for metric in metrics.item_metrics()}

    assert metrics.matched_count == 1
    assert metrics.expected_count == 2
    assert metrics.false_discovery_count == 0
    assert names["risk_detection_rate"] == 0.5
    assert names["false_discovery_rate"] == 0.0


def test_recommendation_quality_uses_judge_scores() -> None:
    case = make_case()
    result = make_result(report=make_report())
    pairs = match_case(case, result)

    metrics = score_case(
        case,
        result,
        pairs,
        judge_scores=[(4.0, "Pertinente et actionnable.")],
    )
    names = {metric.name: metric.value for metric in metrics.item_metrics()}

    assert names["recommendation_quality"] == 4.0


@pytest.mark.parametrize(
    ("judge_score", "expected"),
    [(4.0, 4.0), (5.0, 5.0)],
)
def test_judge_score_is_average(judge_score: float, expected: float) -> None:
    case = make_case()
    result = make_result(report=make_report())
    pairs = match_case(case, result)

    metrics = score_case(case, result, pairs, judge_scores=[(judge_score, "Justification.")])

    assert metrics.recommendation_quality == expected
