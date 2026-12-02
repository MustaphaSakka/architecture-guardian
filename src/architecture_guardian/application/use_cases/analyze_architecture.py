"""Use case: optional qualitative analysis of an existing M3 evaluation."""

from __future__ import annotations

import logging
from dataclasses import replace

from architecture_guardian.application.exceptions import ArchitectureAnalysisError
from architecture_guardian.application.ports import ArchitectureAnalysisProvider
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
    ) -> None:
        self._provider = provider
        self._context_builder = context_builder
        self._grounding_validator = grounding_validator
        self._enabled = enabled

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
        if not self._enabled or enabled is False:
            return self._disabled_report()

        try:
            request = self._context_builder.build(evaluation)
        except ArchitectureAnalysisError as exc:
            logger.warning("AI analysis context unavailable: %s", exc.code.value)
            return self._error_report(
                exc.code,
                exc.message,
                self._empty_metadata(),
            )
        except Exception as exc:
            logger.error("AI context builder raised %s", type(exc).__name__)
            return self._error_report(
                AnalysisErrorCode.AI_UNEXPECTED_ERROR,
                "The AI context builder raised an unexpected error.",
                self._empty_metadata(),
            )

        try:
            report = await self._provider.analyze(request)
        except ArchitectureAnalysisError as exc:
            logger.warning("AI analysis failed: %s", exc.code.value)
            return self._with_context_metadata(
                self._error_report(exc.code, exc.message, self._empty_metadata()),
                request,
            )
        except Exception as exc:
            logger.error("AI analysis raised %s", type(exc).__name__)
            return self._with_context_metadata(
                self._error_report(
                    AnalysisErrorCode.AI_UNEXPECTED_ERROR,
                    "The AI provider raised an unexpected error.",
                    self._empty_metadata(),
                ),
                request,
            )

        report = self._with_context_metadata(report, request)
        if report.status is AnalysisStatus.COMPLETED:
            try:
                report = self._grounding_validator.validate(report, evaluation)
            except Exception as exc:
                logger.error("AI grounding raised %s", type(exc).__name__)
                return self._error_report(
                    AnalysisErrorCode.AI_UNEXPECTED_ERROR,
                    "The AI grounding step raised an unexpected error.",
                    report.metadata,
                )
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
