"""CLI adapter tests."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest

from architecture_guardian.application.dto import ApplicationInfo
from architecture_guardian.application.exceptions import (
    LoadErrorCode,
    RuleCatalogError,
    RuleCatalogErrorCode,
    StructurizrToolError,
    WorkspaceAccessError,
)
from architecture_guardian.application.reporting import (
    ReportBuilder,
    ReportFormat,
    ReportService,
)
from architecture_guardian.domain.rules.enums import GateStatus
from architecture_guardian.infrastructure.reporting import (
    JsonReportRenderer,
    MarkdownReportRenderer,
)
from architecture_guardian.interfaces.cli import run_cli
from architecture_guardian.interfaces.cli.services import CLIServices
from tests.unit.analysis.helpers import evaluation_report
from tests.unit.mcp.helpers import (
    FakeAnalyzeArchitecture,
    FakeEvaluateArchitecture,
    FakeLoadArchitecture,
    analysis_report,
    loaded_architecture,
    skipped_analysis_report,
)


def _application_info() -> ApplicationInfo:
    return ApplicationInfo(
        name="architecture-guardian",
        version="0.1.0",
        environment="test",
    )


def _fixed_clock() -> datetime:
    return datetime(2026, 12, 2, 12, 0, tzinfo=UTC)


def _services(
    *,
    load: FakeLoadArchitecture | None = None,
    evaluate: FakeEvaluateArchitecture | None = None,
    analyze: FakeAnalyzeArchitecture | None = None,
) -> CLIServices:
    application_info = _application_info()
    return CLIServices(
        load_architecture=load or FakeLoadArchitecture(result=loaded_architecture()),
        evaluate_architecture=evaluate or FakeEvaluateArchitecture(result=evaluation_report()),
        analyze_architecture=analyze or FakeAnalyzeArchitecture(result=analysis_report()),
        report_service=ReportService(
            ReportBuilder(application_info, clock=_fixed_clock),
            {
                ReportFormat.JSON: JsonReportRenderer(),
                ReportFormat.MARKDOWN: MarkdownReportRenderer(),
            },
        ),
    )


def test_load_defaults_to_markdown(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = run_cli(_services(), ["load", "workspace.dsl"], version="0.1.0")

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "# Architecture Guardian — Rapport de chargement" in captured.out
    assert captured.err == ""


def test_evaluate_gate_fail_returns_one(
    capsys: pytest.CaptureFixture[str],
) -> None:
    services = _services(
        evaluate=FakeEvaluateArchitecture(result=evaluation_report(gate_status=GateStatus.FAIL))
    )

    exit_code = run_cli(services, ["evaluate", "workspace.dsl"], version="0.1.0")

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "FAIL" in captured.out


def test_evaluate_gate_pass_returns_zero(
    capsys: pytest.CaptureFixture[str],
) -> None:
    services = _services(
        evaluate=FakeEvaluateArchitecture(result=evaluation_report(gate_status=GateStatus.PASS))
    )

    exit_code = run_cli(services, ["evaluate", "workspace.dsl"], version="0.1.0")

    assert exit_code == 0
    assert "PASS" in capsys.readouterr().out


def test_analyze_no_ai_disables_m4_and_keeps_m3_exit_code(
    capsys: pytest.CaptureFixture[str],
) -> None:
    analyze = FakeAnalyzeArchitecture(result=skipped_analysis_report())
    services = _services(analyze=analyze)

    exit_code = run_cli(
        services,
        ["analyze", "workspace.dsl", "--no-ai"],
        version="0.1.0",
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert analyze.enabled is False
    assert "## Analyse qualitative (M4) — consultative" in captured.out
    assert "SKIPPED" in captured.out


def test_analyze_without_no_ai_uses_global_configuration(
    capsys: pytest.CaptureFixture[str],
) -> None:
    analyze = FakeAnalyzeArchitecture(result=analysis_report())
    services = _services(analyze=analyze)

    exit_code = run_cli(
        services,
        ["analyze", "workspace.dsl"],
        version="0.1.0",
    )

    assert exit_code == 0
    assert analyze.enabled is None
    assert "RISK-001" in capsys.readouterr().out


def test_json_format_is_parseable_and_versioned(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = run_cli(
        _services(),
        ["evaluate", "workspace.dsl", "--format", "json"],
        version="0.1.0",
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    payload = json.loads(captured.out)
    assert payload["schema_version"] == "1.0"
    assert payload["analysis_type"] == "evaluate"
    assert payload["deterministic_validation"] is not None
    assert captured.err == ""


@pytest.mark.parametrize(
    ("error", "expected_exit"),
    [
        (
            WorkspaceAccessError(
                LoadErrorCode.WORKSPACE_NOT_FOUND,
                "Workspace file was not found.",
            ),
            2,
        ),
        (
            StructurizrToolError(
                LoadErrorCode.JAVA_NOT_FOUND,
                "Java executable was not found.",
            ),
            3,
        ),
        (
            RuleCatalogError(
                RuleCatalogErrorCode.RULE_CATALOG_INVALID,
                "The rule catalog could not be loaded.",
            ),
            3,
        ),
    ],
)
def test_business_errors_map_to_documented_exit_codes(
    capsys: pytest.CaptureFixture[str],
    error: Exception,
    expected_exit: int,
) -> None:
    if isinstance(error, RuleCatalogError):
        services = _services(evaluate=FakeEvaluateArchitecture(error=error))
        argv = ["evaluate", "workspace.dsl"]
    else:
        services = _services(load=FakeLoadArchitecture(error=error))
        argv = ["load", "workspace.dsl"]

    exit_code = run_cli(services, argv, version="0.1.0")

    captured = capsys.readouterr()
    assert exit_code == expected_exit
    assert captured.out == ""
    assert captured.err


def test_unexpected_error_is_masked_and_returns_three(
    capsys: pytest.CaptureFixture[str],
) -> None:
    services = _services(load=FakeLoadArchitecture(error=RuntimeError("internal-secret-detail")))

    exit_code = run_cli(services, ["load", "workspace.dsl"], version="0.1.0")

    captured = capsys.readouterr()
    assert exit_code == 3
    assert captured.out == ""
    assert "Unexpected error while executing the command." in captured.err
    assert "internal-secret-detail" not in captured.err


def test_invalid_format_is_an_argparse_usage_error() -> None:
    with pytest.raises(SystemExit) as exc_info:
        run_cli(
            _services(),
            ["evaluate", "workspace.dsl", "--format", "xml"],
            version="0.1.0",
        )

    assert exc_info.value.code == 2
