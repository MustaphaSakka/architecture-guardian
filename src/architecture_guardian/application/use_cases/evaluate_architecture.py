"""Use case: evaluate a loaded architecture against a YAML rule catalog."""

from __future__ import annotations

import logging

from architecture_guardian.application.dto import WorkspaceSource
from architecture_guardian.application.exceptions import RuleCatalogError, RuleCatalogErrorCode
from architecture_guardian.application.ports import ArchitectureLoader, RuleCatalogLoader
from architecture_guardian.application.services import QualityGateEvaluator
from architecture_guardian.domain.rules.engine import RuleEngine
from architecture_guardian.domain.rules.enums import EvaluationStatus
from architecture_guardian.domain.rules.report import (
    EvaluationReport,
    EvaluationSummary,
    compute_global_status,
)

logger = logging.getLogger(__name__)


class EvaluateArchitecture:
    """Load an architecture, evaluate enabled rules and apply the quality gate."""

    def __init__(
        self,
        architecture_loader: ArchitectureLoader,
        rule_catalog_loader: RuleCatalogLoader,
        rule_engine: RuleEngine,
        quality_gate_evaluator: QualityGateEvaluator,
    ) -> None:
        self._architecture_loader = architecture_loader
        self._rule_catalog_loader = rule_catalog_loader
        self._rule_engine = rule_engine
        self._quality_gate_evaluator = quality_gate_evaluator

    async def execute(self, source: WorkspaceSource) -> EvaluationReport:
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
