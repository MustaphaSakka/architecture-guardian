"""CLI adapter: parse arguments, call use cases, render reports."""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from collections.abc import Sequence

from architecture_guardian.application.dto import WorkspaceSource
from architecture_guardian.application.exceptions import (
    ArchitectureLoadError,
    LoadErrorCode,
    RuleCatalogError,
)
from architecture_guardian.application.reporting import ReportFormat
from architecture_guardian.domain.rules.enums import GateStatus
from architecture_guardian.interfaces.cli.parser import build_parser
from architecture_guardian.interfaces.cli.services import CLIServices

logger = logging.getLogger(__name__)

EXIT_SUCCESS = 0
EXIT_GATE_FAILED = 1
EXIT_USAGE_OR_VALIDATION = 2
EXIT_TECHNICAL = 3

_VALIDATION_ERROR_CODES = frozenset(
    {
        LoadErrorCode.WORKSPACE_NOT_FOUND,
        LoadErrorCode.WORKSPACE_PATH_NOT_ALLOWED,
        LoadErrorCode.WORKSPACE_EXTENSION_NOT_ALLOWED,
        LoadErrorCode.WORKSPACE_TOO_LARGE,
        LoadErrorCode.DSL_VALIDATION_FAILED,
    }
)


def run_cli(
    services: CLIServices,
    argv: Sequence[str] | None = None,
    *,
    version: str = "0.0.0",
) -> int:
    """Run one CLI command and return its documented exit code."""
    parser = build_parser(version)
    args = parser.parse_args(argv)
    try:
        return asyncio.run(_dispatch(services, args))
    except (ArchitectureLoadError, RuleCatalogError) as exc:
        _print_error(exc)
        return _exit_code_for_error(exc)
    except Exception as exc:
        logger.error("CLI command failed with %s", type(exc).__name__)
        sys.stderr.write("Unexpected error while executing the command.\n")
        return EXIT_TECHNICAL


async def _dispatch(services: CLIServices, args: argparse.Namespace) -> int:
    report_format = ReportFormat(args.format)
    source = WorkspaceSource(path=args.workspace_path)

    if args.command == "load":
        loaded = await services.load_architecture.execute(source)
        report = services.report_service.render_load(
            loaded,
            report_format=report_format,
        )
        sys.stdout.write(report)
        return EXIT_SUCCESS

    evaluation = await services.evaluate_architecture.execute(source)

    if args.command == "evaluate":
        report = services.report_service.render_evaluation(
            evaluation,
            source_path=args.workspace_path,
            report_format=report_format,
        )
        sys.stdout.write(report)
        return _gate_exit_code(evaluation.quality_gate.status)

    enabled = False if args.no_ai else None
    analysis = await services.analyze_architecture.execute(evaluation, enabled=enabled)
    report = services.report_service.render_analysis(
        evaluation,
        analysis,
        source_path=args.workspace_path,
        report_format=report_format,
    )
    sys.stdout.write(report)
    return _gate_exit_code(evaluation.quality_gate.status)


def _gate_exit_code(status: GateStatus) -> int:
    return EXIT_SUCCESS if status is GateStatus.PASS else EXIT_GATE_FAILED


def _exit_code_for_error(exc: ArchitectureLoadError | RuleCatalogError) -> int:
    if isinstance(exc, RuleCatalogError):
        return EXIT_TECHNICAL
    if exc.code in _VALIDATION_ERROR_CODES:
        return EXIT_USAGE_OR_VALIDATION
    return EXIT_TECHNICAL


def _print_error(exc: ArchitectureLoadError | RuleCatalogError) -> None:
    sys.stderr.write(f"{exc.code.value}: {exc.message}\n")
