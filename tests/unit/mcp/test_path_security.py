"""Path-security tests through the real M2 workspace resolver."""

from __future__ import annotations

from pathlib import Path

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from architecture_guardian.application.use_cases import LoadArchitecture
from architecture_guardian.infrastructure.structurizr.loader import StructurizrArchitectureLoader
from architecture_guardian.infrastructure.structurizr.version import STRUCTURIZR_WAR_SHA256
from architecture_guardian.interfaces.mcp.handlers import ArchitectureGuardianMCPHandlers
from tests.unit.analysis.helpers import evaluation_report
from tests.unit.mcp.helpers import (
    FakeAnalyzeArchitecture,
    FakeEvaluateArchitecture,
    analysis_report,
)


def _handlers(tmp_path: Path) -> ArchitectureGuardianMCPHandlers:
    allowed_root = tmp_path / "architecture"
    allowed_root.mkdir()
    loader = StructurizrArchitectureLoader(
        war_path=tmp_path / "missing.war",
        war_sha256=STRUCTURIZR_WAR_SHA256,
        allowed_root=allowed_root,
        java_executable="java",
        timeout_seconds=1.0,
        max_dsl_bytes=1_000,
        max_export_json_bytes=1_000,
    )
    return ArchitectureGuardianMCPHandlers(
        load_architecture=LoadArchitecture(loader),
        evaluate_architecture=FakeEvaluateArchitecture(result=evaluation_report()),
        analyze_architecture=FakeAnalyzeArchitecture(result=analysis_report()),
    )


async def test_mcp_rejects_absolute_workspace_path(tmp_path: Path) -> None:
    outside = tmp_path / "outside.dsl"
    outside.write_text("workspace {}", encoding="utf-8")
    handlers = _handlers(tmp_path)

    with pytest.raises(ToolError, match="WORKSPACE_PATH_NOT_ALLOWED"):
        await handlers.load_architecture(str(outside))


async def test_mcp_rejects_traversal_outside_workspace_root(tmp_path: Path) -> None:
    (tmp_path / "outside.dsl").write_text("workspace {}", encoding="utf-8")
    handlers = _handlers(tmp_path)

    with pytest.raises(ToolError, match="WORKSPACE_PATH_NOT_ALLOWED"):
        await handlers.load_architecture("../outside.dsl")


async def test_mcp_rejects_non_dsl_extension(tmp_path: Path) -> None:
    handlers = _handlers(tmp_path)

    with pytest.raises(ToolError, match="WORKSPACE_EXTENSION_NOT_ALLOWED"):
        await handlers.load_architecture("workspace.txt")
