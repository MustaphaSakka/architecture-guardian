"""Argument parser for the architecture-guardian command."""

from __future__ import annotations

import argparse


def build_parser(version: str) -> argparse.ArgumentParser:
    """Build the CLI parser with load, evaluate and analyze subcommands."""
    parser = argparse.ArgumentParser(
        prog="architecture-guardian",
        description=(
            "Deterministic architecture governance with optional qualitative analysis. "
            "Workspace paths are relative to GUARDIAN_WORKSPACE_ROOT."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {version}")

    subparsers = parser.add_subparsers(dest="command", required=True)

    load = subparsers.add_parser(
        "load",
        help="Load and validate a Structurizr workspace.",
        description="Load, validate and map a Structurizr DSL workspace without running rules.",
    )
    _add_common_arguments(load)

    evaluate = subparsers.add_parser(
        "evaluate",
        help="Run deterministic M3 rules and the quality gate.",
        description="Run deterministic rules, findings and the quality gate.",
    )
    _add_common_arguments(evaluate)

    analyze = subparsers.add_parser(
        "analyze",
        help="Run M3 then optional M4 qualitative analysis.",
        description=(
            "Evaluate once with M3, then optionally run M4 on the same evaluation. "
            "M4 never changes M3 results or the quality gate."
        ),
    )
    _add_common_arguments(analyze)
    analyze.add_argument(
        "--no-ai",
        action="store_true",
        help="Disable M4 for this run; exit status depends only on the M3 quality gate.",
    )
    return parser


def _add_common_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "workspace_path",
        help="Workspace path relative to GUARDIAN_WORKSPACE_ROOT, with a .dsl extension.",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Report format written to stdout (default: markdown).",
    )
