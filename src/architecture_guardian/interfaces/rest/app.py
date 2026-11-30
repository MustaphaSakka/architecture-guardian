"""FastAPI application factory for the REST interface."""

from __future__ import annotations

from fastapi import FastAPI

from architecture_guardian.application.dto import ApplicationInfo
from architecture_guardian.interfaces.rest.errors import register_exception_handlers
from architecture_guardian.interfaces.rest.routes.health import router as health_router

_DESCRIPTION = (
    "Architecture Guardian exposes deterministic architecture governance. "
    "The M1 REST interface currently provides only the health check."
)


def create_rest_app(application_info: ApplicationInfo) -> FastAPI:
    """Create the REST application with its dependencies already assembled."""
    app = FastAPI(
        title=application_info.name,
        version=application_info.version,
        description=_DESCRIPTION,
    )
    app.state.application_info = application_info
    app.include_router(health_router)
    register_exception_handlers(app)
    return app
