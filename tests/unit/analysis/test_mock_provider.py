"""Tests for the deterministic mock and disabled providers."""

from __future__ import annotations

from architecture_guardian.application.services import AnalysisContextBuilder
from architecture_guardian.application.services.analysis_payload import analysis_request_json
from architecture_guardian.domain.analysis import (
    AnalysisErrorCode,
    AnalysisStatus,
    ArchitectureAnalysisRequest,
    OverallAssessment,
)
from architecture_guardian.domain.rules.enums import EvaluationStatus, Severity
from architecture_guardian.domain.rules.results import RuleResult
from architecture_guardian.infrastructure.ai import (
    DisabledArchitectureAnalysisProvider,
    MockArchitectureAnalysisProvider,
)
from tests.unit.analysis.helpers import evaluation_report, rule_result


def _request(results: tuple[RuleResult, ...] = ()) -> ArchitectureAnalysisRequest:
    return AnalysisContextBuilder().build(evaluation_report(results=results))


async def test_mock_is_deterministic() -> None:
    request = _request(
        (rule_result("SEC-001", status=EvaluationStatus.FAIL, severity=Severity.HIGH),)
    )
    provider = MockArchitectureAnalysisProvider()

    first = await provider.analyze(request)
    second = await provider.analyze(request)

    assert first == second


async def test_mock_derives_risks_from_fail_and_error() -> None:
    request = _request(
        (
            rule_result("SEC-001", status=EvaluationStatus.FAIL, severity=Severity.HIGH),
            rule_result(
                "ARCH-001",
                status=EvaluationStatus.ERROR,
                severity=Severity.CRITICAL,
                element_ids=("sys",),
            ),
        )
    )

    report = await MockArchitectureAnalysisProvider().analyze(request)

    assert report.status is AnalysisStatus.COMPLETED
    assert report.metadata.context_characters == len(analysis_request_json(request))
    assert report.metadata.context_characters > 0
    assert report.overall_assessment is OverallAssessment.CRITICAL_RISKS
    assert len(report.risks) == 2
    assert len(report.recommendations) == 2
    assert {risk.related_rule_ids[0] for risk in report.risks} == {"SEC-001", "ARCH-001"}
    assert all(risk.evidence for risk in report.risks)
    assert all(not risk.grounded for risk in report.risks)


async def test_mock_reports_inconclusive_information_and_hypothesis() -> None:
    request = _request(
        (
            rule_result(
                "DOC-001",
                status=EvaluationStatus.INCONCLUSIVE,
                severity=Severity.LOW,
                element_ids=("sys",),
            ),
        )
    )

    report = await MockArchitectureAnalysisProvider().analyze(request)

    assert report.status is AnalysisStatus.COMPLETED
    assert report.overall_assessment is OverallAssessment.INSUFFICIENT_EVIDENCE
    assert len(report.missing_information) == 1
    assert len(report.hypotheses) == 1
    assert report.risks == ()


async def test_mock_reports_sound_when_all_rules_pass() -> None:
    request = _request(
        (
            rule_result("SEC-001", status=EvaluationStatus.PASS, severity=Severity.HIGH),
            rule_result("DB-001", status=EvaluationStatus.PASS, severity=Severity.MEDIUM),
        )
    )

    report = await MockArchitectureAnalysisProvider().analyze(request)

    assert report.overall_assessment is OverallAssessment.SOUND
    assert report.risks == ()
    assert report.observations


async def test_disabled_provider_returns_skipped() -> None:
    report = await DisabledArchitectureAnalysisProvider().analyze(_request())

    assert report.status is AnalysisStatus.SKIPPED
    assert report.error_code is AnalysisErrorCode.AI_DISABLED
    assert report.risks == ()
