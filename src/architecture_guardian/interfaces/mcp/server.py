"""MCP server construction for the Architecture Guardian read-only tools."""

from __future__ import annotations

from typing import Any

from mcp.server import MCPServer
from mcp.types import ToolAnnotations

from architecture_guardian.application.dto import ApplicationInfo
from architecture_guardian.application.ports import Observability
from architecture_guardian.application.use_cases import (
    AnalyzeArchitecture,
    EvaluateArchitecture,
    LoadArchitecture,
)
from architecture_guardian.interfaces.mcp.handlers import ArchitectureGuardianMCPHandlers

_INSTRUCTIONS = """Architecture Guardian exposes read-only architecture governance tools.

- load_architecture loads and validates a Structurizr DSL workspace from the configured
  architecture root and returns a compact C4 summary.
- evaluate_architecture runs the deterministic M3 YAML rules and quality gate.
- analyze_architecture runs M3, then optional M4 qualitative analysis. M3 remains authoritative
  for compliance and the quality gate; M4 never changes M3 results.

Workspace paths must be relative to the configured GUARDIAN_WORKSPACE_ROOT. No tool modifies
architecture files, and no persisted analysis history is available in the MVP.
"""

_READ_ONLY = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    openWorldHint=False,
)


def create_mcp_server(
    application_info: ApplicationInfo,
    load_architecture: LoadArchitecture,
    evaluate_architecture: EvaluateArchitecture,
    analyze_architecture: AnalyzeArchitecture,
    observability: Observability | None = None,
) -> MCPServer[Any]:
    """Create the MCP server with thin handlers injected by the composition root."""
    handlers = ArchitectureGuardianMCPHandlers(
        load_architecture=load_architecture,
        evaluate_architecture=evaluate_architecture,
        analyze_architecture=analyze_architecture,
        observability=observability,
    )
    server: MCPServer[Any] = MCPServer(
        name=application_info.name,
        version=application_info.version,
        instructions=_INSTRUCTIONS,
    )
    server.add_tool(
        handlers.load_architecture,
        name="load_architecture",
        description=(
            "Load and validate a Structurizr DSL workspace from the configured architecture "
            "root. Returns workspace identity, C4 counts, available views and diagnostics."
        ),
        annotations=_READ_ONLY,
        structured_output=True,
    )
    server.add_tool(
        handlers.evaluate_architecture,
        name="evaluate_architecture",
        description=(
            "Run the deterministic M3 YAML rule engine and quality gate. Returns the global "
            "status, quality gate, summary counts, findings and recommendations. M3 is "
            "authoritative for compliance."
        ),
        annotations=_READ_ONLY,
        structured_output=True,
    )
    server.add_tool(
        handlers.analyze_architecture,
        name="analyze_architecture",
        description=(
            "Run M3, then optional M4 qualitative analysis without changing M3 or the quality "
            "gate. Set enable_ai=false to skip M4 for this call; global AI configuration still "
            "controls whether AI is available."
        ),
        annotations=_READ_ONLY,
        structured_output=True,
    )
    return server
