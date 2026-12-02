"""Port for rendering a report document to a concrete format."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from architecture_guardian.application.reporting.document import ReportDocument


class ReportRenderer(Protocol):
    """Render a report document without changing the underlying results."""

    def render(self, document: ReportDocument) -> str:
        """Return the rendered report text."""
        ...
