"""Presentation-neutral reporting document shared by REST and CLI."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from architecture_guardian.application.dto import ApplicationInfo, LoadedArchitecture
from architecture_guardian.domain.analysis import ArchitectureAnalysisReport
from architecture_guardian.domain.exceptions import DomainValidationError
from architecture_guardian.domain.rules.report import EvaluationReport


class ReportKind(StrEnum):
    """The operation a report describes."""

    LOAD = "load"
    EVALUATE = "evaluate"
    ANALYZE = "analyze"


class ReportFormat(StrEnum):
    """Supported report rendering formats."""

    JSON = "json"
    MARKDOWN = "markdown"


@dataclass(frozen=True, slots=True)
class ReportDocument:
    """A thin envelope around already-computed results.

    It deliberately references the existing domain objects instead of copying
    their fields, so reporting cannot become a second business model and can
    never recompute or alter M3 or M4 results.
    """

    kind: ReportKind
    application: ApplicationInfo
    generated_at: datetime
    source_path: str
    loaded: LoadedArchitecture | None = None
    evaluation: EvaluationReport | None = None
    analysis: ArchitectureAnalysisReport | None = None

    def __post_init__(self) -> None:
        if not self.source_path.strip():
            raise DomainValidationError("Report source path must not be empty")
        if self.generated_at.tzinfo is None:
            raise DomainValidationError("Report generation time must be timezone-aware")

        if self.kind is ReportKind.LOAD:
            if self.loaded is None:
                raise DomainValidationError("A load report requires a loaded architecture")
            if self.evaluation is not None or self.analysis is not None:
                raise DomainValidationError("A load report must not contain evaluation results")
            return

        if self.kind is ReportKind.EVALUATE:
            if self.evaluation is None:
                raise DomainValidationError("An evaluation report requires M3 results")
            if self.loaded is not None or self.analysis is not None:
                raise DomainValidationError("An evaluation report contains only M3 results")
            return

        if self.evaluation is None or self.analysis is None:
            raise DomainValidationError("An analysis report requires both M3 and M4 results")
        if self.loaded is not None:
            raise DomainValidationError("An analysis report must not duplicate loaded data")
