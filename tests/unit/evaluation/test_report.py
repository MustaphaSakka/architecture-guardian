"""Tests for evaluation reports."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from architecture_guardian.evaluation.ci import CIMetadata
from architecture_guardian.evaluation.models import (
    CaseAnalysis,
    CaseResult,
    CaseStatus,
)
from architecture_guardian.evaluation.report import (
    DryRunCase,
    build_dry_run_report,
    build_experiment_report,
    render_dry_run,
    render_experiment,
    write_report,
)
from tests.unit.evaluation.helpers import (
    FakeDataset,
    FakeDatasetItem,
    make_case,
    make_provider_failure_report,
    make_report,
    make_result,
    wrapped_case,
)


def test_dry_run_report_shows_valid_and_invalid_cases() -> None:
    text = render_dry_run(
        dataset_name="dataset",
        dataset_version="v1",
        total_items=2,
        cases=(
            DryRunCase(
                item_id="1",
                case_id="M4-001",
                category="direct_database_access",
                expected_risk_count=1,
                status="VALID",
            ),
            DryRunCase(
                item_id="2",
                case_id="M4-004",
                category="multiple_responsibilities",
                expected_risk_count=1,
                status="INVALID",
                errors=("DATASET_UNKNOWN_RELATIONSHIP_DESTINATION:crm",),
            ),
        ),
    )

    assert "Valid cases: 1" in text
    assert "Invalid cases: 1" in text
    assert "M4-004 [INVALID]" in text
    assert "DATASET_UNKNOWN_RELATIONSHIP_DESTINATION" in text
    assert "no AI call" in text


def test_experiment_report_uses_available_metrics_and_na() -> None:
    result = SimpleNamespace(
        name="experiment",
        run_name="run-1",
        experiment_id="exp-1",
        experiment_url="https://langfuse/exp",
        item_results=[
            SimpleNamespace(output={"status": "COMPLETED"}),
            SimpleNamespace(output={"status": "COMPLETED"}),
            SimpleNamespace(output={"status": "DATASET_INVALID"}),
        ],
        run_evaluations=[
            SimpleNamespace(name="risk_detection_rate", value=1.0),
            SimpleNamespace(name="severity_accuracy", value=0.5),
            SimpleNamespace(name="evidence_grounding", value=1.0),
            SimpleNamespace(name="false_discovery_rate", value=0.0),
            SimpleNamespace(name="completion_rate", value=2 / 3),
        ],
    )

    text = render_experiment(result, dataset_name="dataset")

    assert "Total cases: 3" in text
    assert "Completed: 2" in text
    assert "Failed: 1" in text
    assert "Risk detection rate: 100.0 %" in text
    assert "Severity accuracy: 50.0 %" in text
    assert "Recommendation quality: N/A" in text
    assert "https://langfuse/exp" in text


def _as_dict(value: object) -> dict[str, object]:
    assert isinstance(value, dict)
    return value


def _experiment_result(*, recommended: bool = True) -> tuple[Any, FakeDataset]:
    case = make_case()
    raw_input, raw_expected, raw_metadata = wrapped_case(case)
    item = FakeDatasetItem(
        item_id=case.item_id,
        input=raw_input,
        expected_output=raw_expected,
        metadata=raw_metadata,
    )
    evaluations = (
        [SimpleNamespace(name="recommendation_quality", value=4.0, metadata={"scored_count": 1})]
        if recommended
        else []
    )
    item_result = SimpleNamespace(
        item=item,
        output=make_result(report=make_report()).to_payload(),
        evaluations=evaluations,
    )
    return SimpleNamespace(
        item_results=[item_result],
        experiment_id="exp-1",
        experiment_url="https://langfuse/exp-1",
        run_name="run-1",
    ), FakeDataset([item])


def test_json_report_contains_metrics_denominators_and_counts() -> None:
    result, dataset = _experiment_result()

    report = build_experiment_report(
        result,
        dataset=dataset,
        dataset_version="v1",
        config={
            "provider": "opencode_go",
            "model": "deepseek-v4.1-flash",
            "prompt_version": "m4-v1",
            "relationship_descriptions": "include",
            "judge_enabled": True,
            "judge_model": "judge-model",
            "max_concurrency": 1,
        },
        ci_metadata=CIMetadata(
            commit_sha="abc",
            branch="feature",
            pipeline_id="42",
            job_id="43",
        ),
        executed_at="2026-12-11T00:00:00Z",
    )

    assert report["schema_version"] == "1.0"
    assert report["mode"] == "execute"
    assert _as_dict(report["dataset"])["name"] == "architecture-guardian-evaluation-v1"
    assert _as_dict(report["dataset"])["version"] == "v1"
    assert _as_dict(report["run"])["commit_sha"] == "abc"
    assert _as_dict(report["run"])["pipeline_id"] == "42"
    assert _as_dict(report["counts"])["total"] == 1
    assert _as_dict(report["counts"])["completed"] == 1

    metrics = _as_dict(report["metrics"])
    assert _as_dict(metrics["risk_detection_rate"])["value"] == 1.0
    assert _as_dict(metrics["risk_detection_rate"])["denominator"] == 1
    assert _as_dict(metrics["false_discovery_rate"])["value"] == 0.0
    assert _as_dict(metrics["recommendation_quality"])["value"] == 4.0
    assert _as_dict(metrics["recommendation_quality"])["denominator"] == 1


def test_json_report_uses_null_for_undefined_metrics() -> None:
    case = make_case(expected_risks=[])
    case.expected.expected_severity = "NONE"
    case.expected.expected_risk_count = 0
    raw_input, raw_expected, raw_metadata = wrapped_case(case)
    item = FakeDatasetItem(
        item_id=case.item_id,
        input=raw_input,
        expected_output=raw_expected,
        metadata=raw_metadata,
    )
    empty_report = replace(make_report(), risks=())
    result = SimpleNamespace(
        item_results=[
            SimpleNamespace(
                item=item,
                output=make_result(report=empty_report).to_payload(),
                evaluations=[],
            )
        ],
        experiment_id="exp-2",
        experiment_url=None,
        run_name="run-2",
    )

    report = build_experiment_report(
        result,
        dataset=FakeDataset([item]),
        dataset_version="v1",
        config={"judge_enabled": False},
        ci_metadata=CIMetadata(),
    )

    metrics = _as_dict(report["metrics"])
    assert _as_dict(metrics["risk_detection_rate"])["value"] is None
    assert _as_dict(metrics["risk_detection_rate"])["denominator"] == 0
    assert _as_dict(metrics["risk_detection_rate"])["reason"] == "denominator_zero"
    assert _as_dict(metrics["false_discovery_rate"])["value"] is None
    assert _as_dict(metrics["recommendation_quality"])["reason"] == "judge_disabled"
    assert _as_dict(metrics["completion_rate"])["value"] == 1.0


def test_json_report_preserves_case_diagnostics_without_raw_content() -> None:
    failure = make_provider_failure_report()
    analysis = CaseAnalysis.from_report(failure)
    case_result = CaseResult(
        case_id="M4-007",
        status=CaseStatus.FAILED,
        duration_ms=84_742,
        error_code="AI_INVALID_RESPONSE",
        error_type=analysis.error_type,
        validation_stage=analysis.validation_stage,
        invalid_fields=analysis.invalid_fields,
        diagnostic_code=analysis.diagnostic_code,
        finish_reason=analysis.finish_reason,
        content_characters=analysis.content_characters,
        max_output_tokens=analysis.max_output_tokens,
        analysis=analysis,
    )
    case = make_case(case_id="M4-007")
    raw_input, raw_expected, raw_metadata = wrapped_case(case)
    item = FakeDatasetItem(
        item_id=case.item_id,
        input=raw_input,
        expected_output=raw_expected,
        metadata=raw_metadata,
    )
    result = SimpleNamespace(
        item_results=[SimpleNamespace(item=item, output=case_result.to_payload(), evaluations=[])],
        experiment_id="exp-3",
        experiment_url=None,
        run_name="run-3",
    )

    report = build_experiment_report(
        result,
        dataset=FakeDataset([item]),
        dataset_version="v1",
        config={"judge_enabled": False},
        ci_metadata=CIMetadata(),
    )

    cases = report["cases"]
    assert isinstance(cases, list)
    case_entry = _as_dict(cases[0])
    assert case_entry["status"] == "FAILED"
    assert case_entry["validation_stage"] == "domain"
    assert case_entry["diagnostic_code"] == "DOMAIN_EVIDENCE_M3_RULE_ID_REQUIRED"
    serialized = json.dumps(report)
    assert "DOMAIN_EVIDENCE_M3_RULE_ID_REQUIRED" in serialized
    assert "abcdefgh12345678" not in serialized


def test_write_report_creates_parent_directory(tmp_path: Path) -> None:
    destination = tmp_path / "nested" / "report.json"

    write_report(destination, {"schema_version": "1.0"})

    assert json.loads(destination.read_text(encoding="utf-8"))["schema_version"] == "1.0"


def test_dry_run_json_report_is_explicit() -> None:
    report = build_dry_run_report(
        dataset_name="dataset",
        dataset_version="v1",
        cases=[
            DryRunCase(
                item_id="1",
                case_id="M4-001",
                category="direct_database_access",
                expected_risk_count=1,
                status="VALID",
            )
        ],
        config={"judge_enabled": False},
        ci_metadata=CIMetadata(commit_sha="abc"),
    )

    assert report["mode"] == "dry_run"
    assert report["metrics"] is None
    assert _as_dict(report["run"])["commit_sha"] == "abc"
