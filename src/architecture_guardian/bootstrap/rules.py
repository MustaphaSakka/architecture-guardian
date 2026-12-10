"""Composition root for rule evaluation."""

from __future__ import annotations

from architecture_guardian.application.ports import Observability
from architecture_guardian.application.services import QualityGateEvaluator
from architecture_guardian.application.use_cases import EvaluateArchitecture
from architecture_guardian.bootstrap.architecture import create_architecture_loader
from architecture_guardian.domain.rules.engine import RuleEngine
from architecture_guardian.infrastructure.config import Settings
from architecture_guardian.infrastructure.rules import (
    YamlRuleCatalogLoader,
    create_builtin_rule_registry,
)


def create_rule_catalog_loader(settings: Settings) -> YamlRuleCatalogLoader:
    """Build the YAML rule catalog loader with built-in evaluators."""
    return YamlRuleCatalogLoader(
        rules_dir=settings.rules_dir,
        registry=create_builtin_rule_registry(),
    )


def create_evaluate_architecture(
    settings: Settings,
    observability: Observability | None = None,
) -> EvaluateArchitecture:
    """Build the architecture evaluation use case."""
    return EvaluateArchitecture(
        architecture_loader=create_architecture_loader(settings),
        rule_catalog_loader=create_rule_catalog_loader(settings),
        rule_engine=RuleEngine(),
        quality_gate_evaluator=QualityGateEvaluator(),
        observability=observability,
    )
