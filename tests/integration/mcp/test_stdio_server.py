"""End-to-end MCP stdio test using the official Python client."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import pytest
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp.types import CallToolResult

from architecture_guardian.infrastructure.config import Settings
from architecture_guardian.infrastructure.structurizr.version import STRUCTURIZR_WAR_SHA256

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_SETTINGS = Settings()
_WAR = _SETTINGS.structurizr_war_path.resolve()
_ARCHITECTURE_ROOT = _SETTINGS.workspace_root.resolve()

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not _WAR.is_file() or shutil.which("java") is None,
        reason="Structurizr WAR or Java is not available",
    ),
]


def _server_parameters() -> StdioServerParameters:
    env = os.environ.copy()
    env.pop("OPENCODE_API_KEY", None)
    env.pop("ANTHROPIC_API_KEY", None)
    env.update(
        {
            "GUARDIAN_ENVIRONMENT": "test",
            "GUARDIAN_WORKSPACE_ROOT": str(_ARCHITECTURE_ROOT),
            "GUARDIAN_RULES_DIR": str((_PROJECT_ROOT / "rules").resolve()),
            "GUARDIAN_STRUCTURIZR_WAR_PATH": str(_WAR),
            "GUARDIAN_STRUCTURIZR_WAR_SHA256": STRUCTURIZR_WAR_SHA256,
            "GUARDIAN_STRUCTURIZR_TIMEOUT_SECONDS": "120",
            "GUARDIAN_AI_ENABLED": "false",
            "PYTHONIOENCODING": "utf-8",
        }
    )
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "architecture_guardian.interfaces.mcp"],
        env=env,
        cwd=str(_PROJECT_ROOT),
    )


async def test_stdio_server_lists_and_calls_tools() -> None:
    async with (
        stdio_client(_server_parameters(), errlog=sys.stderr) as (read, write),
        ClientSession(read, write, read_timeout_seconds=180) as session,
    ):
        initialized = await session.initialize()
        assert initialized.server_info.name == "architecture-guardian"

        tools = await session.list_tools()
        by_name = {tool.name: tool for tool in tools.tools}
        assert set(by_name) == {
            "load_architecture",
            "evaluate_architecture",
            "analyze_architecture",
        }
        assert "get_analysis_report" not in by_name
        for tool in tools.tools:
            assert tool.annotations is not None
            assert tool.annotations.read_only_hint is True
            assert tool.annotations.open_world_hint is False

        loaded = await session.call_tool(
            "load_architecture",
            {"workspace_path": "workspace.dsl"},
        )
        assert isinstance(loaded, CallToolResult)
        assert loaded.is_error is False
        assert loaded.structured_content is not None
        assert loaded.structured_content["workspace_name"] == "Gestion des Interventions"
        assert loaded.structured_content["c4"]["element_count"] == 22
        assert loaded.structured_content["c4"]["relationship_count"] == 20

        evaluated = await session.call_tool(
            "evaluate_architecture",
            {"workspace_path": "workspace.dsl"},
        )
        assert isinstance(evaluated, CallToolResult)
        assert evaluated.is_error is False
        assert evaluated.structured_content is not None
        assert evaluated.structured_content["quality_gate"]["status"] == "PASS"
        assert evaluated.structured_content["summary"]["rules_evaluated"] == 7

        analyzed = await session.call_tool(
            "analyze_architecture",
            {"workspace_path": "workspace.dsl", "enable_ai": False},
        )
        assert isinstance(analyzed, CallToolResult)
        assert analyzed.is_error is False
        assert analyzed.structured_content is not None
        assert analyzed.structured_content["m3_summary"]["quality_gate_status"] == "PASS"
        assert analyzed.structured_content["analysis"]["status"] == "SKIPPED"
        assert analyzed.structured_content["analysis"]["error_code"] == "AI_DISABLED"

        rejected = await session.call_tool(
            "load_architecture",
            {"workspace_path": str((_ARCHITECTURE_ROOT / "workspace.dsl").resolve())},
        )
        assert isinstance(rejected, CallToolResult)
        assert rejected.is_error is True
        rejected_text = "\n".join(getattr(item, "text", "") for item in rejected.content)
        assert "WORKSPACE_PATH_NOT_ALLOWED" in rejected_text
