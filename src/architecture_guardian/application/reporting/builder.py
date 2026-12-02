"""Build report documents from already-computed use case results."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from architecture_guardian.application.dto import ApplicationInfo, LoadedArchitecture
from architecture_guardian.application.reporting.document import ReportDocument, ReportKind
from architecture_guardian.domain.analysis import ArchitectureAnalysisReport
from architecture_guardian.domain.rules.report import EvaluationReport


def _utc_now() -> datetime:
    return datetime.now(UTC)


class ReportBuilder:
    """Create report documents without reloading or re-evaluating anything."""

    def __init__(
        self,
        application_info: ApplicationInfo,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._application_info = application_info
        self._clock = clock or _utc_now

    def for_load(self, loaded: LoadedArchitecture) -> ReportDocument:
        """Build a report for a successful load operation."""
        return ReportDocument(
            kind=ReportKind.LOAD,
            application=self._application_info,
            generated_at=self._clock(),
            source_path=loaded.source.path,
            loaded=loaded,
        )

    def for_evaluation(
        self,
        evaluation: EvaluationReport,
        *,
        source_path: str,
    ) -> ReportDocument:
        """Build a report for an M3 evaluation."""
        return ReportDocument(
            kind=ReportKind.EVALUATE,
            application=self._application_info,
            generated_at=self._clock(),
            source_path=source_path,
            evaluation=evaluation,
        )

    def for_analysis(
        self,
        evaluation: EvaluationReport,
        analysis: ArchitectureAnalysisReport,
        *,
        source_path: str,
    ) -> ReportDocument:
        """Build a report for an M3 evaluation and its separate M4 analysis."""
        return ReportDocument(
            kind=ReportKind.ANALYZE,
            application=self._application_info,
            generated_at=self._clock(),
            source_path=source_path,
            evaluation=evaluation,
            analysis=analysis,
        )
