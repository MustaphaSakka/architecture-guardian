"""Unit tests for MCP server registration and structured tool calls."""

from __future__ import annotations

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult

from tests.unit.mcp.helpers import create_test_server


async def test_list_tools_exposes_expected_tools_and_annotations() -> None:
    server = create_test_server()

    tools = await server.list_tools()
    by_name = {tool.name: tool for tool in tools}

    assert set(by_name) == {
        "load_architecture",
        "evaluate_architecture",
        "analyze_architecture",
    }
    assert "get_analysis_report" not in by_name
    for tool in tools:
        assert tool.annotations is not None
        assert tool.annotations.read_only_hint is True
        assert tool.annotations.destructive_hint is False
        assert tool.annotations.open_world_hint is False
        assert tool.output_schema is not None
        assert "workspace_path" in tool.input_schema["properties"]

    analyze_schema = by_name["analyze_architecture"].input_schema
    assert "enable_ai" in analyze_schema["properties"]
    assert analyze_schema["properties"]["enable_ai"]["default"] is None


async def test_call_tool_returns_structured_content() -> None:
    server = create_test_server()

    result = await server.call_tool(
        "load_architecture",
        {"workspace_path": "workspace.dsl"},
    )

    assert isinstance(result, CallToolResult)
    assert result.is_error is False
    assert result.structured_content is not None
    assert result.structured_content["workspace_name"] == "Workspace de test"
    assert result.structured_content["c4"]["element_count"] == 4


async def test_call_tool_rejects_blank_workspace_path() -> None:
    server = create_test_server()

    with pytest.raises(ToolError):
        await server.call_tool("load_architecture", {"workspace_path": ""})


async def test_call_tool_rejects_unknown_tool() -> None:
    server = create_test_server()

    with pytest.raises(ToolError):
        await server.call_tool("get_analysis_report", {"workspace_path": "workspace.dsl"})


async def test_analyze_tool_accepts_enable_ai_false() -> None:
    server = create_test_server()

    result = await server.call_tool(
        "analyze_architecture",
        {"workspace_path": "workspace.dsl", "enable_ai": False},
    )

    assert isinstance(result, CallToolResult)
    assert result.is_error is False
    assert result.structured_content is not None
    assert result.structured_content["analysis"]["status"] == "COMPLETED"
    assert result.structured_content["m3_summary"]["quality_gate_status"] == "PASS"
