"""Thin MCP handlers: validate inputs, call use cases, map results, translate errors."""

from __future__ import annotations

import logging
import time
from typing import NoReturn

from mcp.server.mcpserver.exceptions import ToolError

from architecture_guardian.application.dto import WorkspaceSource
from architecture_guardian.application.exceptions import ArchitectureLoadError, RuleCatalogError
from architecture_guardian.application.ports import Observability, Observation
from architecture_guardian.application.services import NullObservability
from architecture_guardian.application.use_cases import (
    AnalyzeArchitecture,
    EvaluateArchitecture,
    LoadArchitecture,
)
from architecture_guardian.domain.analysis import AnalysisStatus, ArchitectureAnalysisReport
from architecture_guardian.domain.rules.report import EvaluationReport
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
        started_ns = time.monotonic_ns()
        with (
            self._observability.attributes(
                trace_name="architecture.load",
                metadata={"interface": "mcp", "tool": "load_architecture"},
                tags=("mcp", "m2"),
            ),
            self._observability.observation(
                "mcp.load_architecture",
                kind="tool",
                metadata={"tool": "load_architecture", "interface": "mcp"},
            ) as observation,
        ):
            try:
                loaded = await self._load_architecture.execute(WorkspaceSource(path=workspace_path))
            except ArchitectureLoadError as exc:
                _record_error(observation, exc.code.value, type(exc).__name__, started_ns)
                self._raise_tool_error(exc)
            except Exception as exc:
                _record_error(observation, "UNEXPECTED_ERROR", type(exc).__name__, started_ns)
                self._raise_unexpected("load_architecture", exc)

            observation.update(
                metadata={
                    "status": "success",
                    "duration_ms": _elapsed_ms(started_ns),
                    "element_count": len(loaded.workspace.model.elements),
                    "relationship_count": len(loaded.workspace.model.relationships),
                    "view_count": len(loaded.workspace.model.views),
                    "diagnostic_count": len(loaded.diagnostics),
                }
            )
            return LoadArchitectureOutput.from_loaded(loaded)

    async def evaluate_architecture(
        self,
        workspace_path: WorkspacePath,
    ) -> EvaluateArchitectureOutput:
        """Run deterministic M3 rules and return the quality gate and findings."""
        started_ns = time.monotonic_ns()
        with (
            self._observability.attributes(
                trace_name="architecture.evaluate",
                metadata={"interface": "mcp", "tool": "evaluate_architecture"},
                tags=("mcp", "m3"),
            ),
            self._observability.observation(
                "mcp.evaluate_architecture",
                kind="tool",
                metadata={"tool": "evaluate_architecture", "interface": "mcp"},
            ) as observation,
        ):
            try:
                report = await self._evaluate_architecture.execute(
                    WorkspaceSource(path=workspace_path)
                )
            except (ArchitectureLoadError, RuleCatalogError) as exc:
                _record_error(observation, exc.code.value, type(exc).__name__, started_ns)
                self._raise_tool_error(exc)
            except Exception as exc:
                _record_error(observation, "UNEXPECTED_ERROR", type(exc).__name__, started_ns)
                self._raise_unexpected("evaluate_architecture", exc)

            observation.update(metadata=_evaluation_metadata(report, started_ns))
            return EvaluateArchitectureOutput.from_report(report)

    async def analyze_architecture(
        self,
        workspace_path: WorkspacePath,
        enable_ai: bool | None = None,
    ) -> AnalyzeArchitectureOutput:
        """Run M3, then optional M4 analysis without changing M3 or the gate."""
        started_ns = time.monotonic_ns()
        with (
            self._observability.attributes(
                trace_name="architecture.analyze",
                metadata={"interface": "mcp", "tool": "analyze_architecture"},
                tags=("mcp", "m3", "m4"),
            ),
            self._observability.observation(
                "mcp.analyze_architecture",
                kind="tool",
                metadata={"tool": "analyze_architecture", "interface": "mcp"},
            ) as tool_observation,
        ):
            analysis_started_ns = time.monotonic_ns()
            try:
                with self._observability.observation(
                    "architecture.analyze",
                    metadata={"interface": "mcp"},
                ) as analysis_observation:
                    try:
                        evaluation = await self._evaluate_architecture.execute(
                            WorkspaceSource(path=workspace_path)
                        )
                        analysis = await self._analyze_architecture.execute(
                            evaluation,
                            enabled=enable_ai,
                        )
                    except (ArchitectureLoadError, RuleCatalogError) as exc:
                        _record_error(
                            analysis_observation,
                            exc.code.value,
                            type(exc).__name__,
                            analysis_started_ns,
                        )
                        raise
                    except Exception as exc:
                        _record_error(
                            analysis_observation,
                            "UNEXPECTED_ERROR",
                            type(exc).__name__,
                            analysis_started_ns,
                        )
                        raise

                    output = AnalyzeArchitectureOutput.from_reports(evaluation, analysis)
                    _record_analysis_summary(
                        analysis_observation,
                        evaluation,
                        analysis,
                        analysis_started_ns,
                    )
                    tool_observation.update(
                        metadata=_analysis_metadata(
                            evaluation,
                            analysis,
                            started_ns,
                        )
                    )
                    return output
            except (ArchitectureLoadError, RuleCatalogError) as exc:
                _record_error(tool_observation, exc.code.value, type(exc).__name__, started_ns)
                self._raise_tool_error(exc)
            except Exception as exc:
                _record_error(
                    tool_observation,
                    "UNEXPECTED_ERROR",
                    type(exc).__name__,
                    started_ns,
                )
                self._raise_unexpected("analyze_architecture", exc)

    @staticmethod
    def _raise_tool_error(exc: ArchitectureLoadError | RuleCatalogError) -> NoReturn:
        raise ToolError(f"{exc.code.value}: {exc.message}") from exc

    @staticmethod
    def _raise_unexpected(tool_name: str, exc: Exception) -> NoReturn:
        logger.error("%s failed with %s", tool_name, type(exc).__name__)
        raise ToolError(f"Unexpected error while executing {tool_name}.") from exc


def _elapsed_ms(started_ns: int) -> int:
    return max(0, (time.monotonic_ns() - started_ns) // 1_000_000)


def _record_error(
    observation: Observation,
    code: str,
    error_type: str,
    started_ns: int,
) -> None:
    observation.update(
        metadata={
            "status": "error",
            "duration_ms": _elapsed_ms(started_ns),
        }
    )
    observation.record_error(code, error_type=error_type)


def _evaluation_metadata(report: EvaluationReport, started_ns: int) -> dict[str, object]:
    return {
        "status": "success",
        "duration_ms": _elapsed_ms(started_ns),
        "global_status": report.global_status.value,
        "quality_gate_status": report.quality_gate.status.value,
        "rules_evaluated": report.summary.rules_evaluated,
        "rules_passed": report.summary.passed,
        "rules_failed": report.summary.failed,
        "element_count": len(report.workspace.model.elements),
        "relationship_count": len(report.workspace.model.relationships),
    }


def _analysis_metadata(
    evaluation: EvaluationReport,
    analysis: ArchitectureAnalysisReport,
    started_ns: int,
) -> dict[str, object]:
    return {
        "status": "success",
        "duration_ms": _elapsed_ms(started_ns),
        "analysis_status": analysis.status.value,
        "global_status": evaluation.global_status.value,
        "quality_gate_status": evaluation.quality_gate.status.value,
        "rules_evaluated": evaluation.summary.rules_evaluated,
        "rules_failed": evaluation.summary.failed,
        "risk_count": len(analysis.risks),
        "recommendation_count": len(analysis.recommendations),
        "grounded_risk_count": sum(1 for risk in analysis.risks if risk.grounded),
        "grounded_recommendation_count": sum(
            1 for recommendation in analysis.recommendations if recommendation.grounded
        ),
    }


def _record_analysis_summary(
    observation: Observation,
    evaluation: EvaluationReport,
    analysis: ArchitectureAnalysisReport,
    started_ns: int,
) -> None:
    metadata: dict[str, object] = {
        "status": "success" if analysis.status is AnalysisStatus.COMPLETED else "error",
        "analysis_status": analysis.status.value,
        "duration_ms": _elapsed_ms(started_ns),
        "global_status": evaluation.global_status.value,
        "quality_gate_status": evaluation.quality_gate.status.value,
        "rules_evaluated": evaluation.summary.rules_evaluated,
        "rules_failed": evaluation.summary.failed,
        "risk_count": len(analysis.risks),
        "recommendation_count": len(analysis.recommendations),
        "grounded_risk_count": sum(1 for risk in analysis.risks if risk.grounded),
        "grounded_recommendation_count": sum(
            1 for recommendation in analysis.recommendations if recommendation.grounded
        ),
    }
    if analysis.error_code is not None:
        metadata["error_code"] = analysis.error_code.value
    observation.update(metadata=metadata)
