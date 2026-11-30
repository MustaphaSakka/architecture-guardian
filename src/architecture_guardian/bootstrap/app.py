"""Composition root for Architecture Guardian."""

from __future__ import annotations

import logging

from fastapi import FastAPI

from architecture_guardian.application.dto import ApplicationInfo
from architecture_guardian.bootstrap.ai import create_analyze_architecture
from architecture_guardian.bootstrap.architecture import create_load_architecture
from architecture_guardian.bootstrap.rules import create_evaluate_architecture
from architecture_guardian.infrastructure.config import Settings
from architecture_guardian.infrastructure.logging import configure_logging
from architecture_guardian.interfaces.rest import create_rest_app

logger = logging.getLogger(__name__)


def create_application(settings: Settings | None = None) -> FastAPI:
    """Assemble configuration, logging and the REST application."""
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
    app = create_rest_app(application_info)
    app.state.load_architecture = create_load_architecture(resolved_settings)
    app.state.evaluate_architecture = create_evaluate_architecture(resolved_settings)
    app.state.analyze_architecture = create_analyze_architecture(resolved_settings)
    return app
