"""Orchestration and CLI for Langfuse-backed M4 evaluation experiments."""

from __future__ import annotations

import argparse
import logging
import sys
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any

from langfuse import Evaluation

from architecture_guardian.application.exceptions import ArchitectureAnalysisError
from architecture_guardian.application.services import (
    NullObservability,
    shutdown_observability,
)
from architecture_guardian.application.use_cases import AnalyzeArchitecture
from architecture_guardian.bootstrap.ai import create_analyze_architecture
from architecture_guardian.bootstrap.observability import (
    create_langfuse_client,
    create_observability,
)
from architecture_guardian.evaluation.adapter import adapt_case
from architecture_guardian.evaluation.ci import CIMetadata, read_ci_metadata
from architecture_guardian.evaluation.dataset import (
    DatasetItemLike,
    DatasetLike,
    LangfuseDatasetReader,
    active_items,
    dataset_version,
)
from architecture_guardian.evaluation.evaluators import (
    CaseMetrics,
    MetricValue,
    aggregate_metrics,
    match_case,
    score_case,
)
from architecture_guardian.evaluation.judge import (
    Judge,
    JudgeConfig,
    OpenCodeGoJudge,
)
from architecture_guardian.evaluation.models import (
    CaseAnalysis,
    CaseResult,
    CaseStatus,
    DatasetCase,
    DatasetCaseError,
    parse_dataset_case,
)
from architecture_guardian.evaluation.report import (
    DryRunCase,
    build_dry_run_report,
    build_experiment_report,
    render_dry_run,
    render_experiment,
    write_report,
)
from architecture_guardian.infrastructure.config import Settings
from architecture_guardian.infrastructure.logging import configure_logging

logger = logging.getLogger(__name__)

_EXPERIMENT_NAME = "architecture-guardian-m4-evaluation"
_DATASET_VERSION_UNKNOWN = "unknown"


class UnknownCaseIdError(ValueError):
    """A requested case id is not present in the active dataset."""

    def __init__(self, case_ids: Sequence[str]) -> None:
        super().__init__("Unknown case id(s): " + ", ".join(sorted(case_ids)))
        self.case_ids = tuple(sorted(case_ids))


@dataclass(frozen=True, slots=True)
class PreparedCase:
    item: DatasetItemLike
    item_id: str
    case: DatasetCase | None
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()

    @property
    def valid(self) -> bool:
        return self.case is not None and not self.errors


def prepare_cases(
    dataset: DatasetLike,
    *,
    include_relationship_descriptions: bool = True,
    case_ids: frozenset[str] | None = None,
) -> tuple[PreparedCase, ...]:
    prepared: list[PreparedCase] = []
    seen_case_ids: set[str] = set()
    for item in active_items(dataset):
        try:
            case = parse_dataset_case(
                item_id=item.id,
                raw_input=item.input,
                raw_expected=item.expected_output,
                raw_metadata=item.metadata,
            )
        except DatasetCaseError as error:
            if case_ids is None:
                prepared.append(
                    PreparedCase(
                        item=item,
                        item_id=item.id,
                        case=None,
                        errors=(error.code,),
                    )
                )
            continue
        seen_case_ids.add(case.payload.case_id)
        if case_ids is not None and case.payload.case_id not in case_ids:
            continue
        adaptation = adapt_case(
            case,
            include_relationship_descriptions=include_relationship_descriptions,
        )
        prepared.append(
            PreparedCase(
                item=item,
                item_id=item.id,
                case=case,
                errors=adaptation.errors,
                warnings=adaptation.warnings,
            )
        )
    if case_ids is not None:
        unknown = case_ids - seen_case_ids
        if unknown:
            raise UnknownCaseIdError(tuple(unknown))
    return tuple(prepared)


def dry_run_cases(prepared: Sequence[PreparedCase]) -> tuple[DryRunCase, ...]:
    return tuple(
        DryRunCase(
            item_id=case.item_id,
            case_id=case.case.payload.case_id if case.case is not None else case.item_id,
            category=case.case.metadata.category if case.case is not None else "",
            expected_risk_count=(
                len(case.case.expected.expected_risks) if case.case is not None else 0
            ),
            status="VALID" if case.valid else "INVALID",
            errors=case.errors,
            warnings=case.warnings,
        )
        for case in prepared
    )


class EvaluationRunner:
    """Run a Langfuse experiment while executing the real M4 use case."""

    def __init__(
        self,
        *,
        settings: Settings,
        analyze: AnalyzeArchitecture,
        judge: Judge | None = None,
        run_name: str | None = None,
        ci_metadata: CIMetadata | None = None,
    ) -> None:
        self._settings = settings
        self._analyze = analyze
        self._judge = judge
        self._run_name = run_name
        self._judge_model = settings.eval_judge_model
        self._ci_metadata = ci_metadata or CIMetadata()
        self.executed_at: str | None = None

    def run(
        self,
        dataset: DatasetLike,
        *,
        items: Sequence[DatasetItemLike] | None = None,
    ) -> Any:
        executed_at_dt = datetime.now(UTC)
        executed_at = executed_at_dt.isoformat()
        self.executed_at = executed_at
        metadata = {
            "dataset": dataset.name,
            "dataset_version": dataset_version(dataset) or _DATASET_VERSION_UNKNOWN,
            "model": self._settings.ai_model,
            "prompt_version": self._settings.ai_prompt_version,
            "judge_model": self._judge_model or "none",
            "judge_prompt_version": self._settings.eval_judge_prompt_version,
            "environment": self._settings.environment,
            "executed_at": executed_at,
            "relationship_descriptions": str(
                self._settings.eval_include_relationship_descriptions
            ).lower(),
        }
        metadata.update(self._ci_metadata.as_experiment_metadata())
        run_name = self._run_name or (
            f"{executed_at_dt.strftime('%Y%m%dT%H%M%SZ')}"
            f"-{_safe_name(self._settings.ai_model)}"
            f"-{_safe_name(self._settings.ai_prompt_version)}"
        )
        return dataset.run_experiment(
            name=_EXPERIMENT_NAME,
            run_name=run_name,
            description=(
                "Automated M4 qualitative analysis evaluation on synthetic Langfuse dataset cases."
            ),
            task=self._task,
            evaluators=[self._evaluator],
            run_evaluators=[self._run_evaluator],
            max_concurrency=self._settings.eval_max_concurrency,
            metadata=metadata,
            items=items,
        )

    async def _task(self, *, item: DatasetItemLike, **kwargs: Any) -> dict[str, object]:
        return (await self._run_item(item)).to_payload()

    async def _run_item(self, item: DatasetItemLike) -> CaseResult:
        started_ns = time.monotonic_ns()
        item_id = str(getattr(item, "id", "unknown"))
        try:
            case = parse_dataset_case(
                item_id=item_id,
                raw_input=item.input,
                raw_expected=item.expected_output,
                raw_metadata=item.metadata,
            )
        except DatasetCaseError as error:
            return CaseResult(
                case_id=item_id,
                status=CaseStatus.DATASET_INVALID,
                duration_ms=_elapsed_ms(started_ns),
                error_code=error.code,
                error_type=type(error).__name__,
                dataset_errors=(error.message,),
            )
        except Exception as error:
            return CaseResult(
                case_id=item_id,
                status=CaseStatus.DATASET_INVALID,
                duration_ms=_elapsed_ms(started_ns),
                error_code="DATASET_UNREADABLE",
                error_type=type(error).__name__,
            )

        adaptation = adapt_case(
            case,
            include_relationship_descriptions=(
                self._settings.eval_include_relationship_descriptions
            ),
        )
        if adaptation.evaluation is None:
            return CaseResult(
                case_id=case.payload.case_id,
                status=CaseStatus.DATASET_INVALID,
                duration_ms=_elapsed_ms(started_ns),
                error_code=_first_error_code(adaptation.errors),
                error_type="DatasetValidationError",
                warnings=adaptation.warnings,
                dataset_errors=adaptation.errors,
            )

        try:
            report = await self._analyze.execute(adaptation.evaluation, enabled=True)
        except ArchitectureAnalysisError as error:
            return CaseResult(
                case_id=case.payload.case_id,
                status=CaseStatus.FAILED,
                duration_ms=_elapsed_ms(started_ns),
                error_code=error.code.value,
                error_type=type(error).__name__,
                warnings=adaptation.warnings,
            )
        except Exception as error:
            return CaseResult(
                case_id=case.payload.case_id,
                status=CaseStatus.FAILED,
                duration_ms=_elapsed_ms(started_ns),
                error_code="UNEXPECTED_ERROR",
                error_type=type(error).__name__,
                warnings=adaptation.warnings,
            )

        status = _case_status(report.status.value)
        analysis = CaseAnalysis.from_report(report)
        return CaseResult(
            case_id=case.payload.case_id,
            status=status,
            duration_ms=_elapsed_ms(started_ns),
            error_code=report.error_code.value if report.error_code is not None else None,
            error_type=analysis.error_type,
            finish_reason=analysis.finish_reason,
            content_characters=analysis.content_characters,
            max_output_tokens=analysis.max_output_tokens,
            validation_stage=analysis.validation_stage,
            invalid_fields=analysis.invalid_fields,
            diagnostic_code=analysis.diagnostic_code,
            analysis=analysis,
            warnings=adaptation.warnings,
        )

    async def _evaluator(
        self,
        *,
        input: Any,
        output: Any,
        expected_output: Any,
        metadata: Any,
        **kwargs: Any,
    ) -> list[Evaluation]:
        try:
            payload = output if isinstance(output, Mapping) else {}
            case_id = str(payload.get("case_id", "unknown"))
            case = parse_dataset_case(
                item_id=case_id,
                raw_input=input,
                raw_expected=expected_output,
                raw_metadata=metadata,
            )
            result = CaseResult.from_payload(payload)
        except Exception:
            return [
                Evaluation(
                    name="case_completed",
                    value=0.0,
                    comment="Case output or dataset item could not be evaluated.",
                )
            ]

        if result.status is not CaseStatus.COMPLETED:
            metrics = score_case(case, result, ())
            return [_to_evaluation(metric) for metric in metrics.item_metrics()]

        pairs = match_case(case, result)
        judge_scores: list[tuple[float, str]] = []
        if self._judge is not None:
            for pair in pairs:
                try:
                    score = await self._judge.score(
                        expected_risk=pair.expected,
                        actual_risk=pair.actual,
                        case_id=case.payload.case_id,
                    )
                    judge_scores.append((float(score.score), score.justification))
                except Exception as error:
                    logger.warning(
                        "Judge failed for %s (%s).",
                        case.payload.case_id,
                        type(error).__name__,
                    )
        metrics = score_case(case, result, pairs, judge_scores=judge_scores)
        return [
            _to_evaluation(metric, judge_model=self._judge_model)
            for metric in metrics.item_metrics(judge_model=self._judge_model)
        ]

    def _run_evaluator(
        self,
        *,
        item_results: Sequence[Any],
        **kwargs: Any,
    ) -> list[Evaluation]:
        metrics_list: list[CaseMetrics] = []
        recommendation_sum = 0.0
        recommendation_count = 0
        for item_result in item_results:
            output = getattr(item_result, "output", None)
            item = getattr(item_result, "item", None)
            if not isinstance(output, Mapping):
                metrics_list.append(_failed_metrics())
                continue
            try:
                case = parse_dataset_case(
                    item_id=str(output.get("case_id", "unknown")),
                    raw_input=getattr(item, "input", None),
                    raw_expected=getattr(item, "expected_output", None),
                    raw_metadata=getattr(item, "metadata", None),
                )
                result = CaseResult.from_payload(output)
                pairs = match_case(case, result)
                metrics = score_case(case, result, pairs)
            except Exception:
                metrics_list.append(_failed_metrics())
                continue
            metrics_list.append(metrics)
            for evaluation in getattr(item_result, "evaluations", ()):
                if getattr(evaluation, "name", None) == "recommendation_quality" and isinstance(
                    getattr(evaluation, "value", None), (int, float)
                ):
                    evaluation_metadata = getattr(evaluation, "metadata", None) or {}
                    scored = evaluation_metadata.get("scored_count", 0)
                    if isinstance(scored, int) and scored > 0:
                        recommendation_sum += float(evaluation.value) * scored
                        recommendation_count += scored

        run_metrics = aggregate_metrics(metrics_list)
        run_metrics = replace(
            run_metrics,
            recommendation_score_sum=recommendation_sum,
            recommendation_scored_count=recommendation_count,
        )
        return [_to_evaluation(metric) for metric in run_metrics.metric_values()]


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    settings = Settings()
    configure_logging(settings.log_level)
    dataset_name = args.dataset or settings.eval_dataset_name
    max_concurrency = args.max_concurrency or settings.eval_max_concurrency
    description_mode = args.relationship_descriptions or (
        "include" if settings.eval_include_relationship_descriptions else "omit"
    )
    include_relationship_descriptions = description_mode == "include"
    try:
        case_ids = _parse_case_ids(args.case_ids)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 2
    ci_metadata = read_ci_metadata()
    if max_concurrency < 1:
        print("max-concurrency must be at least 1.", file=sys.stderr)
        return 2
    if not settings.langfuse_enabled:
        print("Langfuse is disabled. Set GUARDIAN_LANGFUSE_ENABLED=true.", file=sys.stderr)
        return 2
    if not _has_langfuse_keys(settings):
        print("Langfuse public/secret keys are missing.", file=sys.stderr)
        return 2

    client: Any | None = None
    observability = None
    try:
        client = create_langfuse_client(settings)
        dataset = LangfuseDatasetReader(client).get_dataset(dataset_name)
        try:
            prepared = prepare_cases(
                dataset,
                include_relationship_descriptions=include_relationship_descriptions,
                case_ids=case_ids,
            )
        except UnknownCaseIdError as error:
            print(str(error), file=sys.stderr)
            return 2
        if not prepared:
            print("The dataset contains no ACTIVE item.", file=sys.stderr)
            return 2
        if not args.execute:
            dry_cases = dry_run_cases(prepared)
            if args.json_output:
                write_report(
                    args.json_output,
                    build_dry_run_report(
                        dataset_name=dataset.name,
                        dataset_version=dataset_version(dataset),
                        cases=dry_cases,
                        config=_report_config(
                            settings,
                            max_concurrency=max_concurrency,
                            judge_enabled=False,
                            relationship_descriptions=description_mode,
                        ),
                        ci_metadata=ci_metadata,
                    ),
                )
            print(
                render_dry_run(
                    dataset_name=dataset.name,
                    dataset_version=dataset_version(dataset),
                    total_items=len(dataset.items),
                    cases=dry_cases,
                    relationship_descriptions=description_mode,
                )
            )
            return 0

        if not settings.ai_enabled or settings.ai_provider == "disabled":
            print("AI analysis is disabled. Set GUARDIAN_AI_ENABLED=true.", file=sys.stderr)
            return 2
        if settings.ai_provider == "opencode_go" and (
            settings.opencode_api_key is None
            or not settings.opencode_api_key.get_secret_value().strip()
        ):
            print("OPENCODE_API_KEY is missing.", file=sys.stderr)
            return 2
        if args.judge and (
            settings.opencode_api_key is None
            or not settings.opencode_api_key.get_secret_value().strip()
        ):
            print("OPENCODE_API_KEY is required for the judge.", file=sys.stderr)
            return 2

        judge_model = args.judge_model or settings.eval_judge_model
        judge = _build_judge(args, settings, judge_model)
        if args.judge and judge is None:
            print(
                "Judge mode requires GUARDIAN_EVAL_JUDGE_MODEL or --judge-model.",
                file=sys.stderr,
            )
            return 2

        observability = create_observability(
            settings,
            client_factory=lambda _: client,
        )
        analyze = create_analyze_architecture(settings, observability)
        runner_settings = settings.model_copy(
            update={
                "eval_max_concurrency": max_concurrency,
                "eval_judge_model": judge_model,
                "eval_include_relationship_descriptions": (include_relationship_descriptions),
            }
        )
        runner = EvaluationRunner(
            settings=runner_settings,
            analyze=analyze,
            judge=judge,
            run_name=args.run_name,
            ci_metadata=ci_metadata,
        )
        selected_items = (
            [prepared_case.item for prepared_case in prepared] if case_ids is not None else None
        )
        result = runner.run(dataset, items=selected_items)
        if args.json_output:
            write_report(
                args.json_output,
                build_experiment_report(
                    result,
                    dataset=dataset,
                    dataset_version=dataset_version(dataset),
                    config=_report_config(
                        runner_settings,
                        max_concurrency=max_concurrency,
                        judge_enabled=judge is not None,
                        relationship_descriptions=description_mode,
                    ),
                    ci_metadata=ci_metadata,
                    executed_at=runner.executed_at,
                ),
            )
        print(render_experiment(result, dataset_name=dataset.name))
        return 0
    except Exception as error:
        logger.error("Evaluation failed with %s.", type(error).__name__)
        print(f"Evaluation failed: {type(error).__name__}", file=sys.stderr)
        return 3
    finally:
        if observability is not None:
            shutdown_observability(observability)
            if isinstance(observability, NullObservability) and client is not None:
                _safe_client_shutdown(client)
        elif client is not None:
            _safe_client_shutdown(client)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Evaluate the real M4 analysis against a Langfuse dataset. "
            "The default mode is a dry-run without AI calls."
        )
    )
    parser.add_argument("--dataset", default=None, help="Langfuse dataset name.")
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Run the experiment. Without this flag, only validate the dataset.",
    )
    parser.add_argument(
        "--judge",
        action="store_true",
        help="Enable the optional LLM-as-a-judge for recommendation quality.",
    )
    parser.add_argument(
        "--judge-model",
        default=None,
        help="Judge model. Defaults to GUARDIAN_EVAL_JUDGE_MODEL.",
    )
    parser.add_argument(
        "--max-concurrency",
        type=int,
        default=None,
        help="Maximum concurrent M4 executions (default: configuration).",
    )
    parser.add_argument(
        "--relationship-descriptions",
        choices=("include", "omit"),
        default=None,
        help=(
            "Include legitimate relationship descriptions (B) or omit them as a "
            "bias-control configuration (A). Defaults to configuration."
        ),
    )
    parser.add_argument(
        "--case-ids",
        default=None,
        help=(
            "Comma-separated case ids to execute, for example "
            "M4-001,M4-003,M4-007. Unknown ids are rejected."
        ),
    )
    parser.add_argument(
        "--json-output",
        default=None,
        help="Write a versioned JSON report to this path.",
    )
    parser.add_argument(
        "--run-name",
        default=None,
        help="Explicit Langfuse experiment run name.",
    )
    return parser


def _build_judge(
    args: argparse.Namespace,
    settings: Settings,
    judge_model: str | None,
) -> Judge | None:
    if not args.judge or not judge_model:
        return None
    if judge_model == settings.ai_model:
        logger.warning("Judge model is the same as the tested model; interpret scores cautiously.")
    return OpenCodeGoJudge(
        JudgeConfig(
            api_key=settings.opencode_api_key,
            base_url=settings.ai_base_url,
            model=judge_model,
            timeout_seconds=settings.ai_timeout_seconds,
            max_output_tokens=settings.eval_judge_max_output_tokens,
            prompt_version=settings.eval_judge_prompt_version,
            user_agent=f"{settings.app_name}/{settings.app_version}",
        )
    )


def _safe_client_shutdown(client: Any) -> None:
    try:
        client.shutdown()
    except Exception as error:
        logger.warning("Langfuse client shutdown failed (%s).", type(error).__name__)


def _parse_case_ids(value: str | None) -> frozenset[str] | None:
    if value is None:
        return None
    case_ids = [part.strip() for part in value.split(",") if part.strip()]
    if not case_ids:
        raise ValueError("--case-ids must contain at least one case id.")
    return frozenset(case_ids)


def _report_config(
    settings: Settings,
    *,
    max_concurrency: int,
    judge_enabled: bool,
    relationship_descriptions: str,
) -> dict[str, object]:
    return {
        "provider": settings.ai_provider,
        "model": settings.ai_model,
        "prompt_version": settings.ai_prompt_version,
        "relationship_descriptions": relationship_descriptions,
        "judge_enabled": judge_enabled,
        "judge_model": settings.eval_judge_model,
        "max_concurrency": max_concurrency,
        "environment": settings.environment,
    }


def _has_langfuse_keys(settings: Settings) -> bool:
    public_key = settings.langfuse_public_key
    secret_key = settings.langfuse_secret_key
    return bool(
        public_key
        and secret_key
        and public_key.get_secret_value().strip()
        and secret_key.get_secret_value().strip()
    )


def _case_status(value: str) -> CaseStatus:
    try:
        return CaseStatus(value)
    except ValueError:
        return CaseStatus.FAILED


def _first_error_code(errors: Sequence[str]) -> str:
    if not errors:
        return "DATASET_INVALID"
    return errors[0].split(":", 1)[0]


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


def _to_evaluation(metric: MetricValue, *, judge_model: str | None = None) -> Evaluation:
    metadata = dict(metric.metadata)
    if judge_model is not None and metric.name == "recommendation_quality":
        metadata["judge_model"] = judge_model
    return Evaluation(
        name=metric.name,
        value=metric.value,
        comment=metric.comment,
        metadata=metadata,
    )


def _elapsed_ms(started_ns: int) -> int:
    return max(0, (time.monotonic_ns() - started_ns) // 1_000_000)


def _safe_name(value: str) -> str:
    return "".join(
        character if character.isalnum() or character in {"-", "_", "."} else "-"
        for character in value
    )


if __name__ == "__main__":
    raise SystemExit(main())
