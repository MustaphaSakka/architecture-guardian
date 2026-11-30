"""Health-check route."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from architecture_guardian.application.dto import ApplicationInfo
from architecture_guardian.interfaces.rest.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


def _get_application_info(request: Request) -> ApplicationInfo:
    """Read application identity from the composition root's app state."""
    application_info = getattr(request.app.state, "application_info", None)
    if not isinstance(application_info, ApplicationInfo):
        raise RuntimeError("Application info has not been configured")
    return application_info


@router.get(
    "/api/v1/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Health check (API v1 alias)",
    description="Compatibility alias documented by the M0 API contract.",
)
@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Health check",
    description="Return the application identity and status without external dependencies.",
)
def health(
    application_info: Annotated[ApplicationInfo, Depends(_get_application_info)],
) -> HealthResponse:
    """Return a minimal, dependency-free health response."""
    return HealthResponse(
        application=application_info.name,
        version=application_info.version,
        environment=application_info.environment,
    )
