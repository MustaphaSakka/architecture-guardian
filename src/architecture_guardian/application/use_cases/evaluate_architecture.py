"""Use case: evaluate a loaded architecture against a YAML rule catalog."""

from __future__ import annotations

import logging
import re
import time

from architecture_guardian.application.dto import WorkspaceSource
from architecture_guardian.application.exceptions import (
    ArchitectureLoadError,
    RuleCatalogError,
    RuleCatalogErrorCode,
)
from architecture_guardian.application.ports import (
    ArchitectureLoader,
    Observability,
    RuleCatalogLoader,
)
from architecture_guardian.application.services import NullObservability, QualityGateEvaluator
from architecture_guardian.domain.rules.engine import RuleEngine
from architecture_guardian.domain.rules.enums import EvaluationStatus
from architecture_guardian.domain.rules.report import (
    EvaluationReport,
    EvaluationSummary,
    compute_global_status,
)

logger = logging.getLogger(__name__)

_SAFE_WORKSPACE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,99}$")


class EvaluateArchitecture:
    """Load an architecture, evaluate enabled rules and apply the quality gate."""

    def __init__(
        self,
        architecture_loader: ArchitectureLoader,
        rule_catalog_loader: RuleCatalogLoader,
        rule_engine: RuleEngine,
        quality_gate_evaluator: QualityGateEvaluator,
        observability: Observability | None = None,
    ) -> None:
        self._architecture_loader = architecture_loader
        self._rule_catalog_loader = rule_catalog_loader
        self._rule_engine = rule_engine
        self._quality_gate_evaluator = quality_gate_evaluator
        self._observability = observability if observability is not None else NullObservability()

    async def execute(self, source: WorkspaceSource) -> EvaluationReport:
        started_ns = time.monotonic_ns()
        with self._observability.observation("architecture.evaluate") as observation:
            try:
                report = await self._evaluate(source)
            except (ArchitectureLoadError, RuleCatalogError) as error:
                observation.update(
                    metadata={
                        "status": "error",
                        "duration_ms": _elapsed_ms(started_ns),
                    }
                )
                observation.record_error(error.code.value, error_type=type(error).__name__)
                raise
            except Exception as error:
                observation.update(
                    metadata={
                        "status": "error",
                        "duration_ms": _elapsed_ms(started_ns),
                    }
                )
                observation.record_error("UNEXPECTED_ERROR", error_type=type(error).__name__)
                raise

            metadata: dict[str, object] = {
                "status": "success",
                "duration_ms": _elapsed_ms(started_ns),
                "element_count": len(report.workspace.model.elements),
                "relationship_count": len(report.workspace.model.relationships),
                "rules_evaluated": report.summary.rules_evaluated,
                "rules_passed": report.summary.passed,
                "rules_failed": report.summary.failed,
                "rules_inconclusive": report.summary.inconclusive,
                "rules_not_applicable": report.summary.not_applicable,
                "rules_errors": report.summary.errors,
                "quality_gate_status": report.quality_gate.status.value,
                "global_status": report.global_status.value,
                "blocking_rule_count": len(report.quality_gate.blocking_rule_ids),
                "disabled_rule_count": len(report.disabled_rule_ids),
            }
            workspace_id = _safe_workspace_id(report.workspace.id)
            if workspace_id is not None:
                metadata["workspace_id"] = workspace_id
            if report.structurizr_version is not None:
                metadata["structurizr_version"] = report.structurizr_version
            observation.update(
                output={
                    "status": "success",
                    "global_status": report.global_status.value,
                    "quality_gate_status": report.quality_gate.status.value,
                },
                metadata=metadata,
            )
            return report

    async def _evaluate(self, source: WorkspaceSource) -> EvaluationReport:
        loaded = await self._architecture_loader.load(source)
        catalog = self._rule_catalog_loader.load()
        enabled_rules = tuple(rule for rule in catalog.rules if rule.definition.enabled)
        disabled_rule_ids = tuple(
            rule.definition.id for rule in catalog.rules if not rule.definition.enabled
        )
        if not enabled_rules:
            raise RuleCatalogError(
                RuleCatalogErrorCode.NO_ENABLED_RULES,
                "The rule catalog contains no enabled rule.",
            )

        results = self._rule_engine.evaluate(loaded.workspace.model, enabled_rules)
        for result in results:
            if result.status is EvaluationStatus.ERROR:
                logger.warning(
                    "Rule %s returned ERROR (%s)",
                    result.rule_id,
                    result.context.get("error_type", "unknown"),
                )

        summary = EvaluationSummary.from_results(results)
        quality_gate = self._quality_gate_evaluator.evaluate(
            results,
            catalog.quality_gate,
        )
        return EvaluationReport(
            workspace=loaded.workspace,
            diagnostics=loaded.diagnostics,
            results=results,
            summary=summary,
            quality_gate=quality_gate,
            global_status=compute_global_status(results),
            disabled_rule_ids=disabled_rule_ids,
            structurizr_version=loaded.structurizr_version,
        )


def _elapsed_ms(started_ns: int) -> int:
    return max(0, (time.monotonic_ns() - started_ns) // 1_000_000)


def _safe_workspace_id(value: str | None) -> str | None:
    if value is None:
        return None
    return value if _SAFE_WORKSPACE_ID.fullmatch(value) else None
