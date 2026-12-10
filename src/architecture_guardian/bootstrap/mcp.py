"""Composition root and stdio entry point for the MCP server."""

from __future__ import annotations

import logging
from typing import Any

from mcp.server import MCPServer

from architecture_guardian.application.dto import ApplicationInfo
from architecture_guardian.application.ports import Observability
from architecture_guardian.application.services import shutdown_observability
from architecture_guardian.bootstrap.ai import create_analyze_architecture
from architecture_guardian.bootstrap.architecture import create_load_architecture
from architecture_guardian.bootstrap.observability import create_observability
from architecture_guardian.bootstrap.rules import create_evaluate_architecture
from architecture_guardian.infrastructure.config import Settings
from architecture_guardian.infrastructure.logging import configure_logging
from architecture_guardian.interfaces.mcp.server import create_mcp_server as build_mcp_server

logger = logging.getLogger(__name__)


def create_mcp_server(
    settings: Settings | None = None,
    *,
    observability: Observability | None = None,
) -> MCPServer[Any]:
    """Assemble configuration, logging, use cases and the MCP server."""
    resolved_settings = settings if settings is not None else Settings()
    configure_logging(resolved_settings.log_level)

    application_info = ApplicationInfo(
        name=resolved_settings.app_name,
        version=resolved_settings.app_version,
        environment=resolved_settings.environment,
    )
    logger.info(
        "MCP server configured: %s v%s (%s)",
        application_info.name,
        application_info.version,
        application_info.environment,
    )
    resolved_observability = (
        observability if observability is not None else create_observability(resolved_settings)
    )
    return build_mcp_server(
        application_info=application_info,
        load_architecture=create_load_architecture(resolved_settings),
        evaluate_architecture=create_evaluate_architecture(
            resolved_settings,
            resolved_observability,
        ),
        analyze_architecture=create_analyze_architecture(
            resolved_settings,
            resolved_observability,
        ),
        observability=resolved_observability,
    )


def main() -> None:
    """Run the MCP server over stdio and release tracing resources on exit."""
    settings = Settings()
    configure_logging(settings.log_level)
    observability = create_observability(settings)
    try:
        create_mcp_server(settings, observability=observability).run("stdio")
    finally:
        shutdown_observability(observability)
