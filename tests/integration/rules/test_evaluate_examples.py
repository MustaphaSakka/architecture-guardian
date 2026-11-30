"""End-to-end evaluation of the documented M3 examples with the real WAR."""

from __future__ import annotations

import shutil

import pytest

from architecture_guardian.application.dto import WorkspaceSource
from architecture_guardian.application.use_cases import EvaluateArchitecture
from architecture_guardian.bootstrap import create_evaluate_architecture
from architecture_guardian.domain.rules.enums import EvaluationStatus, Severity
from architecture_guardian.domain.rules.report import EvaluationReport
from architecture_guardian.domain.rules.results import RuleResult
from architecture_guardian.infrastructure.config import Settings

_SETTINGS = Settings()
_WAR = _SETTINGS.structurizr_war_path

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not _WAR.is_file() or shutil.which("java") is None,
        reason="Structurizr WAR or Java is not available",
    ),
]


@pytest.fixture(scope="module")
def use_case() -> EvaluateArchitecture:
    return create_evaluate_architecture(Settings())


def _result(report: EvaluationReport, rule_id: str) -> RuleResult:
    for result in report.results:
        if result.rule_id == rule_id:
            return result
    raise AssertionError(f"Rule {rule_id} was not evaluated")


async def test_complete_workspace_passes(use_case: EvaluateArchitecture) -> None:
    report = await use_case.execute(WorkspaceSource("workspace.dsl"))

    assert report.global_status.value == "PASS"
    assert report.quality_gate.status.value == "PASS"
    assert report.summary.rules_evaluated == 7
    assert report.summary.passed == 7
    assert report.summary.failed == 0
    assert report.disabled_rule_ids == ("ARCH-003",)


async def test_compliant_workspace_passes(use_case: EvaluateArchitecture) -> None:
    report = await use_case.execute(WorkspaceSource("examples/interventions-compliant.dsl"))

    assert report.global_status.value == "PASS"
    assert report.quality_gate.status.value == "PASS"
    assert report.summary.passed == 7
    assert report.summary.failed == 0


async def test_incomplete_workspace_is_advisory(use_case: EvaluateArchitecture) -> None:
    report = await use_case.execute(WorkspaceSource("examples/interventions-incomplete.dsl"))

    assert report.global_status.value == "FAIL"
    assert report.quality_gate.status.value == "PASS"
    assert report.summary.passed == 1
    assert report.summary.failed == 2
    assert report.summary.inconclusive == 1
    assert report.summary.not_applicable == 3
    assert report.summary.errors == 0
    assert _result(report, "ARCH-001").status is EvaluationStatus.FAIL
    assert _result(report, "API-001").status is EvaluationStatus.INCONCLUSIVE
    assert _result(report, "TECH-001").status is EvaluationStatus.FAIL


async def test_non_compliant_workspace_fails_quality_gate(
    use_case: EvaluateArchitecture,
) -> None:
    report = await use_case.execute(WorkspaceSource("examples/interventions-non-compliant.dsl"))

    assert report.global_status.value == "FAIL"
    assert report.quality_gate.status.value == "FAIL"
    assert report.summary.failed == 5
    assert report.summary.violations_by_severity[Severity.HIGH] == 3
    assert report.summary.violations_by_severity[Severity.MEDIUM] == 2
    assert set(report.quality_gate.blocking_rule_ids) == {
        "ARCH-002",
        "SEC-001",
        "DB-001",
    }
    assert _result(report, "SEC-001").status is EvaluationStatus.FAIL
    assert _result(report, "DB-001").status is EvaluationStatus.FAIL
    assert _result(report, "API-001").status is EvaluationStatus.FAIL
    assert _result(report, "ARCH-001").status is EvaluationStatus.FAIL
    assert _result(report, "ARCH-002").status is EvaluationStatus.FAIL


async def test_minimal_workspace_reports_not_applicable_rules(
    use_case: EvaluateArchitecture,
) -> None:
    report = await use_case.execute(WorkspaceSource("examples/interventions-minimal.dsl"))

    assert report.global_status.value == "PASS"
    assert report.quality_gate.status.value == "PASS"
    assert report.summary.passed == 3
    assert report.summary.not_applicable == 4
    assert report.summary.failed == 0
