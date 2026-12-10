"""Typed services injected into the CLI adapter."""

from __future__ import annotations

from dataclasses import dataclass, field

from architecture_guardian.application.ports import Observability
from architecture_guardian.application.reporting import ReportService
from architecture_guardian.application.services import NullObservability
from architecture_guardian.application.use_cases import (
    AnalyzeArchitecture,
    EvaluateArchitecture,
    LoadArchitecture,
)


@dataclass(frozen=True, slots=True)
class CLIServices:
    """All application services required by the M6 CLI commands."""

    load_architecture: LoadArchitecture
    evaluate_architecture: EvaluateArchitecture
    analyze_architecture: AnalyzeArchitecture
    report_service: ReportService
    observability: Observability = field(default_factory=NullObservability)
