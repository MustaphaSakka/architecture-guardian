"""Composition root for Architecture Guardian."""

from __future__ import annotations

import logging

from fastapi import FastAPI

from architecture_guardian.application.dto import ApplicationInfo
from architecture_guardian.bootstrap.ai import create_analyze_architecture
from architecture_guardian.bootstrap.architecture import create_load_architecture
from architecture_guardian.bootstrap.observability import create_observability
from architecture_guardian.bootstrap.reporting import create_report_service
from architecture_guardian.bootstrap.rules import create_evaluate_architecture
from architecture_guardian.infrastructure.config import Settings
from architecture_guardian.infrastructure.logging import configure_logging
from architecture_guardian.interfaces.rest import create_rest_app
from architecture_guardian.interfaces.rest.dependencies import RestServices

logger = logging.getLogger(__name__)


def create_application(settings: Settings | None = None) -> FastAPI:
    """Assemble configuration, logging, use cases and the REST application."""
    resolved_settings = settings if settings is not None else Settings()
    configure_logging(resolved_settings.log_level)

    application_info = ApplicationInfo(
        name=resolved_settings.app_name,
        version=resolved_settings.app_version,
        environment=resolved_settings.environment,
    )
    logger.info(
        "Application configured: %s v%s (%s)",
        application_info.name,
        application_info.version,
        application_info.environment,
    )
    observability = create_observability(resolved_settings)
    services = RestServices(
        load_architecture=create_load_architecture(resolved_settings),
        evaluate_architecture=create_evaluate_architecture(
            resolved_settings,
            observability,
        ),
        analyze_architecture=create_analyze_architecture(
            resolved_settings,
            observability,
        ),
        report_service=create_report_service(application_info),
        observability=observability,
    )
    app = create_rest_app(
        application_info,
        services=services,
        max_request_body_bytes=resolved_settings.max_request_body_bytes,
    )
    # Preserve the M1-M5 app state contract while the typed service container
    # remains the primary dependency source for the M6 routes.
    app.state.load_architecture = services.load_architecture
    app.state.evaluate_architecture = services.evaluate_architecture
    app.state.analyze_architecture = services.analyze_architecture
    return app
