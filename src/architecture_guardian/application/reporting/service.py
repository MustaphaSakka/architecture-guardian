"""Render report documents through an injected renderer port."""

from __future__ import annotations

from collections.abc import Mapping

from architecture_guardian.application.dto import LoadedArchitecture
from architecture_guardian.application.ports.report_renderer import ReportRenderer
from architecture_guardian.application.reporting.builder import ReportBuilder
from architecture_guardian.application.reporting.document import (
    ReportDocument,
    ReportFormat,
)
from architecture_guardian.application.reporting.exceptions import (
    UnsupportedReportFormatError,
)
from architecture_guardian.domain.analysis import ArchitectureAnalysisReport
from architecture_guardian.domain.rules.report import EvaluationReport


class ReportService:
    """Build and render reports from existing results, without recomputation."""

    def __init__(
        self,
        builder: ReportBuilder,
        renderers: Mapping[ReportFormat, ReportRenderer],
    ) -> None:
        self._builder = builder
        self._renderers = dict(renderers)

    def render_load(
        self,
        loaded: LoadedArchitecture,
        *,
        report_format: ReportFormat = ReportFormat.JSON,
    ) -> str:
        """Render a load report."""
        return self._render(self._builder.for_load(loaded), report_format)

    def render_evaluation(
        self,
        evaluation: EvaluationReport,
        *,
        source_path: str,
        report_format: ReportFormat = ReportFormat.JSON,
    ) -> str:
        """Render an M3 evaluation report."""
        document = self._builder.for_evaluation(evaluation, source_path=source_path)
        return self._render(document, report_format)

    def render_analysis(
        self,
        evaluation: EvaluationReport,
        analysis: ArchitectureAnalysisReport,
        *,
        source_path: str,
        report_format: ReportFormat = ReportFormat.JSON,
    ) -> str:
        """Render a report containing M3 and its separate M4 analysis."""
        document = self._builder.for_analysis(
            evaluation,
            analysis,
            source_path=source_path,
        )
        return self._render(document, report_format)

    def _render(self, document: ReportDocument, report_format: ReportFormat) -> str:
        renderer = self._renderers.get(report_format)
        if renderer is None:
            raise UnsupportedReportFormatError(
                f"No report renderer is configured for {report_format.value!r}."
            )
        return renderer.render(document)
