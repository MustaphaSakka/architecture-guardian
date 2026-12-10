"""Composition root and console entry point for the Architecture Guardian CLI."""

from __future__ import annotations

from collections.abc import Sequence

from architecture_guardian.application.dto import ApplicationInfo
from architecture_guardian.application.services import shutdown_observability
from architecture_guardian.bootstrap.ai import create_analyze_architecture
from architecture_guardian.bootstrap.architecture import create_load_architecture
from architecture_guardian.bootstrap.observability import create_observability
from architecture_guardian.bootstrap.reporting import create_report_service
from architecture_guardian.bootstrap.rules import create_evaluate_architecture
from architecture_guardian.infrastructure.config import Settings
from architecture_guardian.infrastructure.logging import configure_logging
from architecture_guardian.interfaces.cli import run_cli
from architecture_guardian.interfaces.cli.services import CLIServices


def main(argv: Sequence[str] | None = None) -> int:
    """Assemble dependencies, run the CLI and return its exit code."""
    settings = Settings()
    configure_logging(settings.log_level)
    application_info = ApplicationInfo(
        name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )
    observability = create_observability(settings)
    try:
        services = CLIServices(
            load_architecture=create_load_architecture(settings),
            evaluate_architecture=create_evaluate_architecture(settings, observability),
            analyze_architecture=create_analyze_architecture(settings, observability),
            report_service=create_report_service(application_info),
            observability=observability,
        )
        return run_cli(services, argv, version=application_info.version)
    finally:
        shutdown_observability(observability)


if __name__ == "__main__":
    raise SystemExit(main())
