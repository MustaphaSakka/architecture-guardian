"""Command-line summaries for dry-runs and Langfuse experiments."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any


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
