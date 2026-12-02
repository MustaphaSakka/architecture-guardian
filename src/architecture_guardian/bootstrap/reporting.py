"""Composition root for reporting."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from architecture_guardian.application.dto import ApplicationInfo
from architecture_guardian.application.reporting import (
    ReportBuilder,
    ReportFormat,
    ReportService,
)
from architecture_guardian.infrastructure.reporting import (
    JsonReportRenderer,
    MarkdownReportRenderer,
)


def create_report_service(
    application_info: ApplicationInfo,
    *,
    clock: Callable[[], datetime] | None = None,
) -> ReportService:
    """Build the report service with its JSON and Markdown renderers."""
    return ReportService(
        ReportBuilder(application_info, clock=clock),
        {
            ReportFormat.JSON: JsonReportRenderer(),
            ReportFormat.MARKDOWN: MarkdownReportRenderer(),
        },
    )
