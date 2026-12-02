"""JSON renderer for the public report contract."""

from __future__ import annotations

import json

from architecture_guardian.application.reporting.document import ReportDocument
from architecture_guardian.infrastructure.reporting.serialization import report_payload


class JsonReportRenderer:
    """Render a report document as stable, UTF-8 JSON."""

    def render(self, document: ReportDocument) -> str:
        return (
            json.dumps(
                report_payload(document),
                ensure_ascii=False,
                indent=2,
                sort_keys=False,
            )
            + "\n"
        )
