"""Port for one stateless qualitative architecture analysis call."""

from __future__ import annotations

from typing import Protocol

from architecture_guardian.domain.analysis import (
    ArchitectureAnalysisReport,
    ArchitectureAnalysisRequest,
)


class ArchitectureAnalysisProvider(Protocol):
    """Produce a structured qualitative analysis from safe, bounded context.

    Implementations must make exactly one provider call per invocation, must not
    use tools, and must never mutate the deterministic M3 evaluation.
    """

    async def analyze(self, request: ArchitectureAnalysisRequest) -> ArchitectureAnalysisReport:
        """Analyze the request or return a controlled SKIPPED/FAILED/REFUSED report."""
        ...
