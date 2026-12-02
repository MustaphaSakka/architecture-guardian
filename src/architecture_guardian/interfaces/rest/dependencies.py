"""Typed dependencies injected by the REST composition root."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Request

from architecture_guardian.application.reporting import ReportService
from architecture_guardian.application.use_cases import (
    AnalyzeArchitecture,
    EvaluateArchitecture,
    LoadArchitecture,
)


@dataclass(frozen=True, slots=True)
class RestServices:
    """All application services required by the M6 REST routes."""

    load_architecture: LoadArchitecture
    evaluate_architecture: EvaluateArchitecture
    analyze_architecture: AnalyzeArchitecture
    report_service: ReportService


def get_rest_services(request: Request) -> RestServices:
    """Return the services assembled by the REST composition root."""
    services = getattr(request.app.state, "services", None)
    if not isinstance(services, RestServices):
        raise RuntimeError("REST services have not been configured")
    return services
