"""Use case: optional qualitative analysis of an existing M3 evaluation."""

from __future__ import annotations

import logging
import time
from dataclasses import replace

from architecture_guardian.application.exceptions import ArchitectureAnalysisError
from architecture_guardian.application.ports import (
    ArchitectureAnalysisProvider,
    Observability,
    Observation,
    ObservationLevel,
)
from architecture_guardian.application.services import NullObservability
from architecture_guardian.application.services.analysis_context_builder import (
    AnalysisContextBuilder,
)
from architecture_guardian.application.services.analysis_grounding import (
    AnalysisGroundingValidator,
)
from architecture_guardian.domain.analysis import (
    AnalysisErrorCode,
    AnalysisMetadata,
    AnalysisStatus,
    ArchitectureAnalysisReport,
    ArchitectureAnalysisRequest,
)
from architecture_guardian.domain.rules.report import EvaluationReport

logger = logging.getLogger(__name__)

_SKIPPED_CODES = {
    AnalysisErrorCode.AI_DISABLED,
    AnalysisErrorCode.AI_INSUFFICIENT_CONTEXT,
}
_NO_PROVIDER_REQUEST_CODES = {
    AnalysisErrorCode.AI_DISABLED,
    AnalysisErrorCode.AI_NOT_CONFIGURED,
    AnalysisErrorCode.AI_INSUFFICIENT_CONTEXT,
    AnalysisErrorCode.AI_CONTEXT_TOO_LARGE,
}
_SENTINEL_MODEL_VALUES = frozenset({"none", "not_called", "disabled"})


class AnalyzeArchitecture:
    """Run one optional AI analysis without changing the M3 evaluation.

    The use case accepts an already-computed :class:`EvaluationReport`. It never
    re-runs, mutates or replaces deterministic results or the quality gate.
    """

    def __init__(
        self,
        provider: ArchitectureAnalysisProvider,
        context_builder: AnalysisContextBuilder,
        grounding_validator: AnalysisGroundingValidator,
        *,
        enabled: bool = True,
        observability: Observability | None = None,
    ) -> None:
        self._provider = provider
        self._context_builder = context_builder
        self._grounding_validator = grounding_validator
        self._enabled = enabled
        self._observability = observability if observability is not None else NullObservability()

    async def execute(
        self,
        evaluation: EvaluationReport,
        *,
        enabled: bool | None = None,
    ) -> ArchitectureAnalysisReport:
        """Build safe context, call the provider once and ground its references.

        ``enabled=False`` disables analysis for this call only. ``enabled=True``
        cannot override a global configuration that disables AI.
        """
        started_ns = time.monotonic_ns()
        if self._observability.current_trace_id() is None:
            with (
                self._observability.attributes(trace_name="architecture.analyze"),
                self._observability.observation("architecture.analyze") as root,
            ):
                try:
                    report = await self._execute(evaluation, enabled=enabled)
                except Exception as error:
                    _record_unexpected(root, error, started_ns)
                    raise
                _update_analysis_summary(root, report, started_ns)
                return report
        return await self._execute(evaluation, enabled=enabled)

    async def _execute(
        self,
        evaluation: EvaluationReport,
        *,
        enabled: bool | None,
    ) -> ArchitectureAnalysisReport:
        started_ns = time.monotonic_ns()
        with self._observability.observation("analysis.qualitative") as observation:
            try:
                report = await self._run(evaluation, enabled=enabled)
            except Exception as error:
                _record_unexpected(observation, error, started_ns)
                raise
            _update_analysis_summary(observation, report, started_ns)
            return report

    async def _run(
        self,
        evaluation: EvaluationReport,
        *,
        enabled: bool | None,
    ) -> ArchitectureAnalysisReport:
        if not self._enabled or enabled is False:
            return self._disabled_report()

        context_started_ns = time.monotonic_ns()
        with self._observability.observation("analysis.context") as context_span:
            try:
                request = self._context_builder.build(evaluation)
            except ArchitectureAnalysisError as exc:
                logger.warning("AI analysis context unavailable: %s", exc.code.value)
                _record_step_error(
                    context_span,
                    exc.code.value,
                    type(exc).__name__,
                    context_started_ns,
                )
                return self._error_report(
                    exc.code,
                    exc.message,
                    self._empty_metadata(),
                )
            except Exception as exc:
                logger.error("AI context builder raised %s", type(exc).__name__)
                _record_step_error(
                    context_span,
                    "UNEXPECTED_ERROR",
                    type(exc).__name__,
                    context_started_ns,
                )
                return self._error_report(
                    AnalysisErrorCode.AI_UNEXPECTED_ERROR,
                    "The AI context builder raised an unexpected error.",
                    self._empty_metadata(),
                )
            _update_context_span(context_span, request, context_started_ns)

        generation_started_ns = time.monotonic_ns()
        with self._observability.observation(
            "analysis.generation",
            kind="generation",
        ) as generation_span:
            try:
                report = await self._provider.analyze(request)
            except ArchitectureAnalysisError as exc:
                logger.warning("AI analysis failed: %s", exc.code.value)
                report = self._error_report(
                    exc.code,
                    exc.message,
                    self._empty_metadata(),
                )
            except Exception as exc:
                logger.error("AI analysis raised %s", type(exc).__name__)
                report = self._error_report(
                    AnalysisErrorCode.AI_UNEXPECTED_ERROR,
                    "The AI provider raised an unexpected error.",
                    self._empty_metadata(),
                )
            report = self._with_context_metadata(report, request)
            _update_generation_span(generation_span, report, generation_started_ns)

        if report.status is not AnalysisStatus.COMPLETED:
            return report

        grounding_started_ns = time.monotonic_ns()
        with self._observability.observation("analysis.grounding") as grounding_span:
            try:
                grounded = self._grounding_validator.validate(report, evaluation)
            except Exception as exc:
                logger.error("AI grounding raised %s", type(exc).__name__)
                _record_step_error(
                    grounding_span,
                    "UNEXPECTED_ERROR",
                    type(exc).__name__,
                    grounding_started_ns,
                )
                return self._error_report(
                    AnalysisErrorCode.AI_UNEXPECTED_ERROR,
                    "The AI grounding step raised an unexpected error.",
                    report.metadata,
                )
            _update_grounding_span(grounding_span, grounded, grounding_started_ns)
            report = grounded

        logger.info(
            "AI analysis finished: status=%s provider=%s model=%s",
            report.status.value,
            report.metadata.provider,
            report.metadata.model,
        )
        return report

    def _with_context_metadata(
        self,
        report: ArchitectureAnalysisReport,
        request: ArchitectureAnalysisRequest,
    ) -> ArchitectureAnalysisReport:
        context_characters = (
            0 if report.error_code in _NO_PROVIDER_REQUEST_CODES else request.context_characters
        )
        metadata = replace(
            report.metadata,
            context_characters=context_characters,
            context_truncated=request.context_truncated,
            omitted_elements=len(request.omitted_element_ids),
            omitted_relationships=len(request.omitted_relationship_ids),
            omitted_rules=len(request.omitted_rule_ids),
        )
        return replace(
            report,
            metadata=metadata,
            context_warnings=request.warnings,
        )

    @staticmethod
    def _disabled_report() -> ArchitectureAnalysisReport:
        return AnalyzeArchitecture._error_report(
            AnalysisErrorCode.AI_DISABLED,
            "L'analyse IA est desactivee.",
            AnalysisMetadata(
                provider="disabled",
                model="none",
                prompt_version="none",
                response_format="none",
            ),
        )

    @staticmethod
    def _error_report(
        code: AnalysisErrorCode,
        message: str,
        metadata: AnalysisMetadata,
    ) -> ArchitectureAnalysisReport:
        if code is AnalysisErrorCode.AI_REFUSED:
            status = AnalysisStatus.REFUSED
        elif code in _SKIPPED_CODES:
            status = AnalysisStatus.SKIPPED
        else:
            status = AnalysisStatus.FAILED
        return ArchitectureAnalysisReport(
            status=status,
            summary=message,
            metadata=metadata,
            error_code=code,
            error_message=message,
        )

    @staticmethod
    def _empty_metadata() -> AnalysisMetadata:
        return AnalysisMetadata(
            provider="not_called",
            model="not_called",
            prompt_version="not_called",
            response_format="not_called",
        )


def _elapsed_ms(started_ns: int) -> int:
    return max(0, (time.monotonic_ns() - started_ns) // 1_000_000)


def _status_label(report: ArchitectureAnalysisReport) -> str:
    return "success" if report.status is AnalysisStatus.COMPLETED else "error"


def _token_metadata(metadata: AnalysisMetadata) -> dict[str, int]:
    tokens: dict[str, int] = {}
    for key, value in (
        ("input_tokens", metadata.input_tokens),
        ("output_tokens", metadata.output_tokens),
        ("total_tokens", metadata.total_tokens),
        ("reasoning_tokens", metadata.reasoning_tokens),
    ):
        if value is not None:
            tokens[key] = value
    return tokens


def _add_optional_text(
    metadata: dict[str, object],
    key: str,
    value: str | None,
    *,
    sentinels: frozenset[str] = frozenset(),
) -> None:
    if value is not None and value not in sentinels:
        metadata[key] = value


def _record_step_error(
    observation: Observation,
    code: str,
    error_type: str,
    started_ns: int,
) -> None:
    observation.update(metadata={"status": "error", "duration_ms": _elapsed_ms(started_ns)})
    observation.record_error(code, error_type=error_type)


def _record_unexpected(observation: Observation, error: Exception, started_ns: int) -> None:
    _record_step_error(observation, "UNEXPECTED_ERROR", type(error).__name__, started_ns)


def _update_context_span(
    observation: Observation,
    request: ArchitectureAnalysisRequest,
    started_ns: int,
) -> None:
    observation.update(
        metadata={
            "status": "success",
            "duration_ms": _elapsed_ms(started_ns),
            "context_characters": request.context_characters,
            "context_truncated": request.context_truncated,
            "element_count": len(request.elements),
            "relationship_count": len(request.relationships),
            "rules_evaluated": len(request.rule_results),
            "omitted_elements": len(request.omitted_element_ids),
            "omitted_relationships": len(request.omitted_relationship_ids),
            "omitted_rules": len(request.omitted_rule_ids),
            "context_warning_count": len(request.warnings),
        }
    )


def _update_generation_span(
    observation: Observation,
    report: ArchitectureAnalysisReport,
    started_ns: int,
) -> None:
    metadata: dict[str, object] = {
        "status": _status_label(report),
        "analysis_status": report.status.value,
        "duration_ms": _elapsed_ms(started_ns),
        "provider": report.metadata.provider,
        "response_format": report.metadata.response_format,
    }
    _add_optional_text(
        metadata,
        "model",
        report.metadata.model,
        sentinels=_SENTINEL_MODEL_VALUES,
    )
    _add_optional_text(
        metadata,
        "prompt_version",
        report.metadata.prompt_version,
        sentinels=frozenset({"none", "not_called"}),
    )
    if report.metadata.max_output_tokens is not None:
        metadata["max_output_tokens"] = report.metadata.max_output_tokens
    if report.metadata.finish_reason is not None:
        metadata["finish_reason"] = report.metadata.finish_reason
    if report.metadata.content_characters is not None:
        metadata["content_characters"] = report.metadata.content_characters
    if report.error_code is not None:
        metadata["error_code"] = report.error_code.value
    metadata.update(_token_metadata(report.metadata))

    level: ObservationLevel
    if report.status is AnalysisStatus.COMPLETED:
        level = "DEFAULT"
        status_message = None
    elif report.status is AnalysisStatus.SKIPPED:
        level = "WARNING"
        status_message = report.error_code.value if report.error_code is not None else None
    else:
        level = "ERROR"
        status_message = report.error_code.value if report.error_code is not None else None

    usage_details = _token_metadata(report.metadata)
    model = report.metadata.model if report.metadata.model not in _SENTINEL_MODEL_VALUES else None
    observation.update(
        metadata=metadata,
        model=model,
        usage_details=usage_details or None,
        level=level,
        status_message=status_message,
    )


def _update_grounding_span(
    observation: Observation,
    report: ArchitectureAnalysisReport,
    started_ns: int,
) -> None:
    observation.update(
        metadata={
            "status": "success",
            "duration_ms": _elapsed_ms(started_ns),
            "grounded_risk_count": sum(1 for risk in report.risks if risk.grounded),
            "total_risk_count": len(report.risks),
            "grounded_recommendation_count": sum(
                1 for recommendation in report.recommendations if recommendation.grounded
            ),
            "total_recommendation_count": len(report.recommendations),
            "grounding_warning_count": len(report.grounding_warnings),
        }
    )


def _update_analysis_summary(
    observation: Observation,
    report: ArchitectureAnalysisReport,
    started_ns: int,
) -> None:
    metadata: dict[str, object] = {
        "status": _status_label(report),
        "analysis_status": report.status.value,
        "duration_ms": _elapsed_ms(started_ns),
        "provider": report.metadata.provider,
        "response_format": report.metadata.response_format,
        "risk_count": len(report.risks),
        "recommendation_count": len(report.recommendations),
        "observation_count": len(report.observations),
        "hypothesis_count": len(report.hypotheses),
        "missing_information_count": len(report.missing_information),
        "grounded_risk_count": sum(1 for risk in report.risks if risk.grounded),
        "grounded_recommendation_count": sum(
            1 for recommendation in report.recommendations if recommendation.grounded
        ),
        "grounding_warning_count": len(report.grounding_warnings),
        "context_characters": report.metadata.context_characters,
        "context_truncated": report.metadata.context_truncated,
        "omitted_elements": report.metadata.omitted_elements,
        "omitted_relationships": report.metadata.omitted_relationships,
        "omitted_rules": report.metadata.omitted_rules,
        "context_warning_count": len(report.context_warnings),
    }
    _add_optional_text(
        metadata,
        "model",
        report.metadata.model,
        sentinels=_SENTINEL_MODEL_VALUES,
    )
    _add_optional_text(
        metadata,
        "prompt_version",
        report.metadata.prompt_version,
        sentinels=frozenset({"none", "not_called"}),
    )
    if report.overall_assessment is not None:
        metadata["overall_assessment"] = report.overall_assessment.value
    if report.error_code is not None:
        metadata["error_code"] = report.error_code.value
    if report.metadata.finish_reason is not None:
        metadata["finish_reason"] = report.metadata.finish_reason
    metadata.update(_token_metadata(report.metadata))
    if report.risks:
        confidences = [risk.confidence for risk in report.risks]
        metadata["risk_confidence_min"] = min(confidences)
        metadata["risk_confidence_max"] = max(confidences)
        metadata["risk_confidence_avg"] = sum(confidences) / len(confidences)
    observation.update(metadata=metadata)
