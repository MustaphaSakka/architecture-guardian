"""Command-line summaries for dry-runs and Langfuse experiments."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from architecture_guardian.evaluation.ci import CIMetadata
from architecture_guardian.evaluation.dataset import DatasetLike
from architecture_guardian.evaluation.evaluators import (
    CaseMetrics,
    aggregate_metrics,
    match_case,
    score_case,
)
from architecture_guardian.evaluation.models import (
    CaseResult,
    CaseStatus,
    parse_dataset_case,
)


@dataclass(frozen=True, slots=True)
class DryRunCase:
    item_id: str
    case_id: str
    category: str
    expected_risk_count: int
    status: str
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


def render_dry_run(
    *,
    dataset_name: str,
    dataset_version: str,
    total_items: int,
    cases: Sequence[DryRunCase],
    relationship_descriptions: str = "include",
) -> str:
    valid = sum(1 for case in cases if case.status == "VALID")
    invalid = len(cases) - valid
    lines = [
        f"Dataset: {dataset_name}",
        f"Dataset version: {dataset_version or 'unknown'}",
        f"Total items: {total_items}",
        f"Valid cases: {valid}",
        f"Invalid cases: {invalid}",
        f"Relationship descriptions: {relationship_descriptions}",
        "",
    ]
    for case in cases:
        marker = "OK" if case.status == "VALID" else case.status
        lines.append(
            f"- {case.case_id} [{marker}] category={case.category} "
            f"expected_risks={case.expected_risk_count}"
        )
        for warning in case.warnings:
            lines.append(f"    warning: {warning}")
        for error in case.errors:
            lines.append(f"    error: {error}")
    lines.append("")
    lines.append("Dry-run: no AI call and no experiment created.")
    return "\n".join(lines)


def render_experiment(result: Any, *, dataset_name: str | None = None) -> str:
    item_results = list(getattr(result, "item_results", ()))
    total = len(item_results)
    completed = 0
    for item_result in item_results:
        output = getattr(item_result, "output", None)
        if isinstance(output, dict) and output.get("status") == "COMPLETED":
            completed += 1

    metrics: dict[str, float] = {}
    for evaluation in getattr(result, "run_evaluations", ()):
        name = getattr(evaluation, "name", None)
        value = getattr(evaluation, "value", None)
        if isinstance(name, str) and isinstance(value, (int, float)):
            metrics[name] = float(value)

    lines = [
        f"Dataset: {dataset_name or getattr(result, 'name', 'unknown')}",
        f"Experiment: {getattr(result, 'run_name', 'unknown')}",
        f"Experiment ID: {getattr(result, 'experiment_id', 'unknown')}",
        f"Total cases: {total}",
        f"Completed: {completed}",
        f"Failed: {total - completed}",
        "",
        f"Risk detection rate: {_percent(metrics.get('risk_detection_rate'))}",
        f"Severity accuracy: {_percent(metrics.get('severity_accuracy'))}",
        f"Recommendation quality: {_quality(metrics.get('recommendation_quality'))}",
        f"Evidence grounding: {_percent(metrics.get('evidence_grounding'))}",
        f"False discovery rate: {_percent(metrics.get('false_discovery_rate'))}",
        f"Completion rate: {_percent(metrics.get('completion_rate'))}",
    ]
    url = getattr(result, "experiment_url", None)
    if url:
        lines.append(f"Experiment URL: {url}")
    return "\n".join(lines)


def _percent(value: float | None) -> str:
    if value is None:
        return "N/A"
    return f"{value * 100:.1f} %"


def _quality(value: float | None) -> str:
    if value is None:
        return "N/A (judge disabled or no matched risk)"
    return f"{value:.2f}/5"


def build_dry_run_report(
    *,
    dataset_name: str,
    dataset_version: str,
    cases: Sequence[DryRunCase],
    config: Mapping[str, object],
    ci_metadata: CIMetadata,
) -> dict[str, object]:
    valid = sum(1 for case in cases if case.status == "VALID")
    return {
        "schema_version": "1.0",
        "mode": "dry_run",
        "dataset": {
            "name": dataset_name,
            "version": dataset_version or None,
            "semantic_version": None,
        },
        "run": _run_block(None, ci_metadata, executed_at=None),
        "config": dict(config),
        "counts": {
            "total": len(cases),
            "valid": valid,
            "invalid": len(cases) - valid,
            "completed": 0,
            "failed": 0,
        },
        "metrics": None,
        "cases": [
            {
                "case_id": case.case_id,
                "status": case.status,
                "errors": list(case.errors),
                "warnings": list(case.warnings),
            }
            for case in cases
        ],
    }


def build_experiment_report(
    result: Any,
    *,
    dataset: DatasetLike,
    dataset_version: str,
    config: Mapping[str, object],
    ci_metadata: CIMetadata,
    executed_at: str | None = None,
) -> dict[str, object]:
    item_results = list(getattr(result, "item_results", ()))
    metrics_list: list[CaseMetrics] = []
    recommendation_sum = 0.0
    recommendation_count = 0
    cases: list[dict[str, object]] = []
    completed = 0
    invalid = 0

    for item_result in item_results:
        output = getattr(item_result, "output", None)
        item = getattr(item_result, "item", None)
        if not isinstance(output, Mapping):
            metrics_list.append(_failed_metrics())
            cases.append(_missing_case_entry())
            continue
        try:
            result_payload = CaseResult.from_payload(output)
            case = parse_dataset_case(
                item_id=str(output.get("case_id", "unknown")),
                raw_input=getattr(item, "input", None),
                raw_expected=getattr(item, "expected_output", None),
                raw_metadata=getattr(item, "metadata", None),
            )
            pairs = match_case(case, result_payload)
            metrics = score_case(case, result_payload, pairs)
        except Exception:
            metrics_list.append(_failed_metrics())
            cases.append(_case_entry_from_payload(output, None))
            continue

        metrics_list.append(metrics)
        if result_payload.status is CaseStatus.COMPLETED:
            completed += 1
        if result_payload.status is CaseStatus.DATASET_INVALID:
            invalid += 1
        for evaluation in getattr(item_result, "evaluations", ()):
            if getattr(evaluation, "name", None) == "recommendation_quality" and isinstance(
                getattr(evaluation, "value", None), (int, float)
            ):
                evaluation_metadata = getattr(evaluation, "metadata", None) or {}
                scored = evaluation_metadata.get("scored_count", 0)
                if isinstance(scored, int) and scored > 0:
                    recommendation_sum += float(evaluation.value) * scored
                    recommendation_count += scored
        cases.append(
            _case_entry_from_payload(
                output,
                case,
                risk_count=len(result_payload.analysis.risks)
                if result_payload.analysis is not None
                else 0,
                recommendation_count=len(result_payload.analysis.recommendations)
                if result_payload.analysis is not None
                else 0,
            )
        )

    run_metrics = aggregate_metrics(metrics_list)
    run_metrics = replace(
        run_metrics,
        recommendation_score_sum=recommendation_sum,
        recommendation_scored_count=recommendation_count,
    )
    total = len(item_results)
    return {
        "schema_version": "1.0",
        "mode": "execute",
        "dataset": {
            "name": dataset.name,
            "version": dataset_version or None,
            "semantic_version": _dataset_semantic_version(dataset),
        },
        "run": _run_block(result, ci_metadata, executed_at=executed_at),
        "config": dict(config),
        "counts": {
            "total": total,
            "valid": total - invalid,
            "invalid": invalid,
            "completed": completed,
            "failed": total - completed,
            "expected_risks": run_metrics.expected_count,
            "produced_risks": run_metrics.actual_count,
            "matched_risks": run_metrics.matched_count,
        },
        "metrics": _metrics_block(run_metrics, config),
        "cases": cases,
    }


def write_report(path: str | Path, payload: Mapping[str, object]) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _run_block(
    result: Any | None,
    ci_metadata: CIMetadata,
    *,
    executed_at: str | None,
) -> dict[str, object]:
    return {
        "experiment_id": getattr(result, "experiment_id", None) if result else None,
        "experiment_url": getattr(result, "experiment_url", None) if result else None,
        "run_name": getattr(result, "run_name", None) if result else None,
        "executed_at": executed_at,
        "commit_sha": ci_metadata.commit_sha,
        "branch": ci_metadata.branch,
        "pipeline_id": ci_metadata.pipeline_id,
        "job_id": ci_metadata.job_id,
    }


def _metrics_block(
    run_metrics: Any,
    config: Mapping[str, object],
) -> dict[str, object]:
    judge_enabled = bool(config.get("judge_enabled", False))
    return {
        "risk_detection_rate": _metric_entry(
            run_metrics.risk_detection_rate,
            run_metrics.matched_count,
            run_metrics.expected_count,
            higher_is_better=True,
        ),
        "severity_accuracy": _metric_entry(
            run_metrics.severity_accuracy,
            run_metrics.severity_correct,
            run_metrics.matched_count,
            higher_is_better=True,
        ),
        "evidence_grounding": _metric_entry(
            run_metrics.evidence_grounding,
            run_metrics.grounded_matched,
            run_metrics.matched_count,
            higher_is_better=True,
        ),
        "false_discovery_rate": _metric_entry(
            run_metrics.false_discovery_rate,
            run_metrics.false_discovery_count,
            run_metrics.actual_count,
            higher_is_better=False,
        ),
        "completion_rate": _metric_entry(
            run_metrics.completion_rate,
            run_metrics.completed_cases,
            run_metrics.total_cases,
            higher_is_better=True,
        ),
        "recommendation_quality": _metric_entry(
            run_metrics.recommendation_quality,
            None,
            run_metrics.recommendation_scored_count,
            higher_is_better=True,
            reason=None if judge_enabled else "judge_disabled",
        ),
    }


def _metric_entry(
    value: float | None,
    numerator: int | None,
    denominator: int,
    *,
    higher_is_better: bool,
    reason: str | None = None,
) -> dict[str, object]:
    resolved_reason = reason
    if value is None and denominator == 0 and resolved_reason is None:
        resolved_reason = "denominator_zero"
    return {
        "value": value,
        "numerator": numerator,
        "denominator": denominator,
        "higher_is_better": higher_is_better,
        "reason": resolved_reason,
    }


def _case_entry_from_payload(
    output: Mapping[str, object],
    case: Any | None,
    *,
    risk_count: int = 0,
    recommendation_count: int = 0,
) -> dict[str, object]:
    result = CaseResult.from_payload(output)
    return {
        "case_id": result.case_id,
        "status": result.status.value,
        "error_type": result.error_type,
        "validation_stage": result.validation_stage,
        "invalid_fields": list(result.invalid_fields),
        "diagnostic_code": result.diagnostic_code,
        "duration_ms": result.duration_ms,
        "finish_reason": result.finish_reason,
        "content_characters": result.content_characters,
        "max_output_tokens": result.max_output_tokens,
        "expected_risk_count": len(case.expected.expected_risks) if case else 0,
        "risk_count": risk_count,
        "recommendation_count": recommendation_count,
    }


def _missing_case_entry() -> dict[str, object]:
    return {
        "case_id": "unknown",
        "status": "MISSING_RESULT",
        "error_type": "MissingResult",
        "validation_stage": None,
        "invalid_fields": [],
        "diagnostic_code": None,
        "duration_ms": 0,
        "finish_reason": None,
        "content_characters": None,
        "max_output_tokens": None,
        "expected_risk_count": 0,
        "risk_count": 0,
        "recommendation_count": 0,
    }


def _failed_metrics() -> CaseMetrics:
    return CaseMetrics(
        status=CaseStatus.FAILED,
        expected_count=0,
        actual_count=0,
        matched_count=0,
        severity_correct=0,
        grounded_matched=0,
        false_discovery_count=0,
    )


def _dataset_semantic_version(dataset: DatasetLike) -> str | None:
    for item in dataset.items:
        metadata = getattr(item, "metadata", None)
        if isinstance(metadata, Mapping):
            nested = metadata.get("metadata", metadata)
            if isinstance(nested, Mapping):
                value = nested.get("dataset_version")
                if isinstance(value, str) and value.strip():
                    return value.strip()
    return None
