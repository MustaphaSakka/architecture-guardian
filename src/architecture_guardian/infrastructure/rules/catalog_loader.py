"""YAML rule catalog loading and strict validation."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from architecture_guardian.application.exceptions import RuleCatalogError, RuleCatalogErrorCode
from architecture_guardian.domain.exceptions import DomainValidationError
from architecture_guardian.domain.rules.catalog import RuleCatalog
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.quality_gate import QualityGatePolicy
from architecture_guardian.infrastructure.rules.config_models import (
    QualityGateConfigModel,
    RuleFileModel,
)
from architecture_guardian.infrastructure.rules.registry import RuleRegistry

_QUALITY_GATE_NAMES = {"quality-gate.yaml", "quality-gate.yml"}


class YamlRuleCatalogLoader:
    """Load all YAML rule files and the quality gate policy."""

    def __init__(self, rules_dir: Path, registry: RuleRegistry) -> None:
        self._rules_dir = Path(rules_dir)
        self._registry = registry

    def load(self) -> RuleCatalog:
        if not self._rules_dir.is_dir():
            raise RuleCatalogError(
                RuleCatalogErrorCode.RULE_CATALOG_NOT_FOUND,
                "Rule catalog directory was not found.",
            )

        quality_gate = self._load_quality_gate()
        rule_paths = self._rule_paths()
        if not rule_paths:
            raise RuleCatalogError(
                RuleCatalogErrorCode.EMPTY_RULE_CATALOG,
                "Rule catalog contains no rule file.",
            )

        rules = []
        seen_ids: set[str] = set()
        for path in rule_paths:
            raw_file = self._read_yaml(path)
            try:
                file_model = RuleFileModel.model_validate(raw_file)
            except ValidationError as exc:
                raise RuleCatalogError(
                    RuleCatalogErrorCode.RULE_CATALOG_INVALID,
                    f"Invalid rule file '{path.name}'.",
                ) from exc

            for config in file_model.rules:
                if config.id in seen_ids:
                    raise RuleCatalogError(
                        RuleCatalogErrorCode.DUPLICATE_RULE_ID,
                        f"Duplicate rule id '{config.id}'.",
                    )
                seen_ids.add(config.id)
                try:
                    parameters = self._registry.normalize_parameters(
                        config.rule_type,
                        config.parameters,
                        rule_id=config.id,
                    )
                    definition = RuleDefinition(
                        id=config.id,
                        name=config.name,
                        description=config.description,
                        version=config.version,
                        owner=config.owner,
                        created_at=config.created_at,
                        updated_at=config.updated_at,
                        standard=config.standard,
                        category=config.category,
                        rule_type=config.rule_type,
                        severity=config.severity,
                        enabled=config.enabled,
                        parameters=parameters,
                        recommendation=config.recommendation,
                    )
                    rules.append(self._registry.build(definition))
                except RuleCatalogError as exc:
                    raise RuleCatalogError(
                        exc.code,
                        f"{exc.message} (rule {config.id}, file {path.name})",
                    ) from exc
                except DomainValidationError as exc:
                    raise RuleCatalogError(
                        RuleCatalogErrorCode.RULE_CATALOG_INVALID,
                        f"Invalid rule {config.id} in file '{path.name}'.",
                    ) from exc

        try:
            return RuleCatalog(rules=tuple(rules), quality_gate=quality_gate)
        except DomainValidationError as exc:
            raise RuleCatalogError(
                RuleCatalogErrorCode.RULE_CATALOG_INVALID,
                "Invalid rule catalog.",
            ) from exc

    def _load_quality_gate(self) -> QualityGatePolicy:
        path = next(
            (
                candidate
                for candidate in (
                    self._rules_dir / "quality-gate.yaml",
                    self._rules_dir / "quality-gate.yml",
                )
                if candidate.is_file()
            ),
            None,
        )
        if path is None:
            raise RuleCatalogError(
                RuleCatalogErrorCode.INVALID_QUALITY_GATE,
                "quality-gate.yaml was not found.",
            )
        raw = self._read_yaml(path)
        try:
            model = QualityGateConfigModel.model_validate(raw)
        except ValidationError as exc:
            raise RuleCatalogError(
                RuleCatalogErrorCode.INVALID_QUALITY_GATE,
                "Invalid quality gate configuration.",
            ) from exc
        return QualityGatePolicy(
            blocking_severities=frozenset(model.blocking_severities),
            fail_on_inconclusive=model.fail_on_inconclusive,
        )

    def _rule_paths(self) -> tuple[Path, ...]:
        candidates = [
            path
            for path in self._rules_dir.iterdir()
            if path.is_file()
            and path.suffix.lower() in {".yaml", ".yml"}
            and path.name not in _QUALITY_GATE_NAMES
        ]
        return tuple(sorted(candidates, key=lambda path: path.name))

    def _read_yaml(self, path: Path) -> Mapping[str, Any]:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise RuleCatalogError(
                RuleCatalogErrorCode.RULE_CATALOG_INVALID,
                f"Unable to read rule file '{path.name}'.",
            ) from exc
        try:
            data = yaml.safe_load(text)
        except yaml.YAMLError as exc:
            raise RuleCatalogError(
                RuleCatalogErrorCode.YAML_INVALID,
                f"Invalid YAML in '{path.name}'.",
            ) from exc
        if not isinstance(data, Mapping):
            raise RuleCatalogError(
                RuleCatalogErrorCode.RULE_CATALOG_INVALID,
                f"Rule file '{path.name}' must contain an object.",
            )
        return data
