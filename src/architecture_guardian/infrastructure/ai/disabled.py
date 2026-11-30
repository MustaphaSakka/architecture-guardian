"""Provider used when optional AI analysis is disabled."""

from __future__ import annotations

from architecture_guardian.domain.analysis import (
    AnalysisErrorCode,
    AnalysisMetadata,
    AnalysisStatus,
    ArchitectureAnalysisReport,
    ArchitectureAnalysisRequest,
)


class DisabledArchitectureAnalysisProvider:
    """Return a deterministic SKIPPED report without any network access."""

    async def analyze(self, request: ArchitectureAnalysisRequest) -> ArchitectureAnalysisReport:
        return ArchitectureAnalysisReport(
            status=AnalysisStatus.SKIPPED,
            summary="L'analyse IA est desactivee.",
            metadata=AnalysisMetadata(
                provider="disabled",
                model="none",
                prompt_version="none",
                response_format="none",
            ),
            error_code=AnalysisErrorCode.AI_DISABLED,
            error_message="L'analyse IA est desactivee.",
        )
