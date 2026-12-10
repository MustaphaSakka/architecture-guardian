"""Tests for evaluation reports."""

from __future__ import annotations

from types import SimpleNamespace

from architecture_guardian.evaluation.report import (
    DryRunCase,
    render_dry_run,
    render_experiment,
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
