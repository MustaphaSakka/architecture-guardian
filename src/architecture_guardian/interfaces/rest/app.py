"""FastAPI application factory for the REST interface."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from architecture_guardian.application.dto import ApplicationInfo
from architecture_guardian.application.services import shutdown_observability
from architecture_guardian.interfaces.rest.dependencies import RestServices
from architecture_guardian.interfaces.rest.errors import register_exception_handlers
from architecture_guardian.interfaces.rest.middleware import BodySizeLimitMiddleware
from architecture_guardian.interfaces.rest.routes.architectures import (
    router as architectures_router,
)
from architecture_guardian.interfaces.rest.routes.health import router as health_router

_DESCRIPTION = (
    "Architecture Guardian exposes deterministic architecture governance and optional "
    "qualitative analysis. M3 remains authoritative for compliance and the quality gate."
)


def create_rest_app(
    application_info: ApplicationInfo,
    *,
    services: RestServices | None = None,
    max_request_body_bytes: int = 16_384,
) -> FastAPI:
    """Create the REST application with its dependencies already assembled."""

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        if services is not None:
            shutdown_observability(services.observability)

    app = FastAPI(
        title=application_info.name,
        version=application_info.version,
        description=_DESCRIPTION,
        lifespan=lifespan,
    )
    app.state.application_info = application_info
    if services is not None:
        app.state.services = services
        app.include_router(architectures_router)
    app.add_middleware(BodySizeLimitMiddleware, max_body_bytes=max_request_body_bytes)
    app.include_router(health_router)
    register_exception_handlers(app)
    return app
