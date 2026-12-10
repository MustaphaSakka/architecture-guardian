"""Thin MCP handlers: validate inputs, call use cases, map results, translate errors."""

from __future__ import annotations

import logging
from typing import NoReturn

from mcp.server.mcpserver.exceptions import ToolError

from architecture_guardian.application.dto import WorkspaceSource
from architecture_guardian.application.exceptions import ArchitectureLoadError, RuleCatalogError
from architecture_guardian.application.ports import Observability
from architecture_guardian.application.services import NullObservability
from architecture_guardian.application.use_cases import (
    AnalyzeArchitecture,
    EvaluateArchitecture,
    LoadArchitecture,
)
from architecture_guardian.interfaces.mcp.schemas import (
    AnalyzeArchitectureOutput,
    EvaluateArchitectureOutput,
    LoadArchitectureOutput,
    WorkspacePath,
)

logger = logging.getLogger(__name__)


class ArchitectureGuardianMCPHandlers:
    """MCP-facing handlers with no business logic of their own."""

    def __init__(
        self,
        load_architecture: LoadArchitecture,
        evaluate_architecture: EvaluateArchitecture,
        analyze_architecture: AnalyzeArchitecture,
        observability: Observability | None = None,
    ) -> None:
        self._load_architecture = load_architecture
        self._evaluate_architecture = evaluate_architecture
        self._analyze_architecture = analyze_architecture
        self._observability = observability if observability is not None else NullObservability()

    async def load_architecture(self, workspace_path: WorkspacePath) -> LoadArchitectureOutput:
        """Load, validate and summarize a Structurizr workspace."""
        try:
            loaded = await self._load_architecture.execute(WorkspaceSource(path=workspace_path))
        except ArchitectureLoadError as exc:
            self._raise_tool_error(exc)
        except Exception as exc:
            self._raise_unexpected("load_architecture", exc)
        return LoadArchitectureOutput.from_loaded(loaded)

    async def evaluate_architecture(
        self,
        workspace_path: WorkspacePath,
    ) -> EvaluateArchitectureOutput:
        """Run deterministic M3 rules and return the quality gate and findings."""
        try:
            report = await self._evaluate_architecture.execute(WorkspaceSource(path=workspace_path))
        except (ArchitectureLoadError, RuleCatalogError) as exc:
            self._raise_tool_error(exc)
        except Exception as exc:
            self._raise_unexpected("evaluate_architecture", exc)
        return EvaluateArchitectureOutput.from_report(report)

    async def analyze_architecture(
        self,
        workspace_path: WorkspacePath,
        enable_ai: bool | None = None,
    ) -> AnalyzeArchitectureOutput:
        """Run M3, then optional M4 analysis without changing M3 or the gate."""
        try:
            evaluation = await self._evaluate_architecture.execute(
                WorkspaceSource(path=workspace_path)
            )
            analysis = await self._analyze_architecture.execute(
                evaluation,
                enabled=enable_ai,
            )
        except (ArchitectureLoadError, RuleCatalogError) as exc:
            self._raise_tool_error(exc)
        except Exception as exc:
            self._raise_unexpected("analyze_architecture", exc)
        return AnalyzeArchitectureOutput.from_reports(evaluation, analysis)

    @staticmethod
    def _raise_tool_error(exc: ArchitectureLoadError | RuleCatalogError) -> NoReturn:
        raise ToolError(f"{exc.code.value}: {exc.message}") from exc

    @staticmethod
    def _raise_unexpected(tool_name: str, exc: Exception) -> NoReturn:
        logger.error("%s failed with %s", tool_name, type(exc).__name__)
        raise ToolError(f"Unexpected error while executing {tool_name}.") from exc
