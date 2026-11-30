"""Tests for strict YAML rule catalog loading."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from architecture_guardian.application.exceptions import RuleCatalogError, RuleCatalogErrorCode
from architecture_guardian.domain.rules.catalog import RuleCatalog
from architecture_guardian.infrastructure.rules import (
    YamlRuleCatalogLoader,
    create_builtin_rule_registry,
)

_PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _rule_dict(**overrides: Any) -> dict[str, Any]:
    rule: dict[str, Any] = {
        "id": "TST-001",
        "name": "Test rule",
        "description": "Test description",
        "version": "1.0.0",
        "owner": "test-owner",
        "created_at": "2026-11-29",
        "updated_at": "2026-11-30",
        "standard": "Test standard",
        "category": "architecture",
        "rule_type": "descriptions_present",
        "severity": "LOW",
        "enabled": True,
        "parameters": {
            "element_types": ["CONTAINER"],
            "include_relationships": False,
        },
        "recommendation": "Test recommendation.",
    }
    rule.update(overrides)
    return rule


def _quality_gate() -> dict[str, Any]:
    return {
        "version": "1",
        "blocking_severities": ["CRITICAL", "HIGH"],
        "fail_on_inconclusive": False,
    }


def _write_catalog(
    directory: Path,
    rules: list[dict[str, Any]],
    *,
    quality_gate: dict[str, Any] | None = None,
) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "quality-gate.yaml").write_text(
        yaml.safe_dump(quality_gate or _quality_gate(), sort_keys=False),
        encoding="utf-8",
    )
    (directory / "rules.yaml").write_text(
        yaml.safe_dump({"version": "1", "rules": rules}, sort_keys=False),
        encoding="utf-8",
    )


def _load(directory: Path) -> RuleCatalog:
    return YamlRuleCatalogLoader(
        rules_dir=directory,
        registry=create_builtin_rule_registry(),
    ).load()


def test_loads_project_catalog() -> None:
    catalog = _load(_PROJECT_ROOT / "rules")

    assert len(catalog.rules) == 8
    assert sum(1 for rule in catalog.rules if rule.definition.enabled) == 7
    assert [rule.definition.id for rule in catalog.rules if not rule.definition.enabled] == [
        "ARCH-003"
    ]
    assert {severity.value for severity in catalog.quality_gate.blocking_severities} == {
        "CRITICAL",
        "HIGH",
    }
    assert catalog.quality_gate.fail_on_inconclusive is False


def test_rule_parameters_are_normalized(tmp_path: Path) -> None:
    _write_catalog(tmp_path, [_rule_dict()])
    catalog = _load(tmp_path)

    parameters = catalog.rules[0].definition.parameters
    assert parameters["element_types"] == ["CONTAINER"]
    assert parameters["include_relationships"] is False


def test_invalid_yaml_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "quality-gate.yaml").write_text(
        yaml.safe_dump(_quality_gate()),
        encoding="utf-8",
    )
    (tmp_path / "broken.yaml").write_text("rules: [", encoding="utf-8")

    with pytest.raises(RuleCatalogError) as error:
        _load(tmp_path)

    assert error.value.code is RuleCatalogErrorCode.YAML_INVALID


def test_missing_quality_gate_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "rules.yaml").write_text(
        yaml.safe_dump({"version": "1", "rules": [_rule_dict()]}),
        encoding="utf-8",
    )

    with pytest.raises(RuleCatalogError) as error:
        _load(tmp_path)

    assert error.value.code is RuleCatalogErrorCode.INVALID_QUALITY_GATE


def test_missing_catalog_directory_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(RuleCatalogError) as error:
        _load(tmp_path / "missing")

    assert error.value.code is RuleCatalogErrorCode.RULE_CATALOG_NOT_FOUND


def test_empty_catalog_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "quality-gate.yaml").write_text(
        yaml.safe_dump(_quality_gate()),
        encoding="utf-8",
    )

    with pytest.raises(RuleCatalogError) as error:
        _load(tmp_path)

    assert error.value.code is RuleCatalogErrorCode.EMPTY_RULE_CATALOG


def test_duplicate_rule_id_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "quality-gate.yaml").write_text(
        yaml.safe_dump(_quality_gate()),
        encoding="utf-8",
    )
    for name in ("a.yaml", "b.yaml"):
        (tmp_path / name).write_text(
            yaml.safe_dump({"version": "1", "rules": [_rule_dict()]}),
            encoding="utf-8",
        )

    with pytest.raises(RuleCatalogError) as error:
        _load(tmp_path)

    assert error.value.code is RuleCatalogErrorCode.DUPLICATE_RULE_ID


def test_unknown_severity_is_rejected(tmp_path: Path) -> None:
    _write_catalog(tmp_path, [_rule_dict(severity="SEVERE")])

    with pytest.raises(RuleCatalogError) as error:
        _load(tmp_path)

    assert error.value.code is RuleCatalogErrorCode.RULE_CATALOG_INVALID


def test_missing_required_field_is_rejected(tmp_path: Path) -> None:
    rule = _rule_dict()
    del rule["owner"]
    _write_catalog(tmp_path, [rule])

    with pytest.raises(RuleCatalogError) as error:
        _load(tmp_path)

    assert error.value.code is RuleCatalogErrorCode.RULE_CATALOG_INVALID


def test_unknown_rule_type_is_rejected(tmp_path: Path) -> None:
    _write_catalog(tmp_path, [_rule_dict(rule_type="unknown_rule_type")])

    with pytest.raises(RuleCatalogError) as error:
        _load(tmp_path)

    assert error.value.code is RuleCatalogErrorCode.UNKNOWN_RULE_TYPE


def test_invalid_rule_parameters_are_rejected(tmp_path: Path) -> None:
    _write_catalog(
        tmp_path,
        [
            _rule_dict(
                rule_type="required_views",
                parameters={"required_views": []},
            )
        ],
    )

    with pytest.raises(RuleCatalogError) as error:
        _load(tmp_path)

    assert error.value.code is RuleCatalogErrorCode.INVALID_RULE_PARAMETERS


def test_invalid_quality_gate_is_rejected(tmp_path: Path) -> None:
    _write_catalog(
        tmp_path,
        [_rule_dict()],
        quality_gate={
            "version": "1",
            "blocking_severities": ["SEVERE"],
            "fail_on_inconclusive": False,
        },
    )

    with pytest.raises(RuleCatalogError) as error:
        _load(tmp_path)

    assert error.value.code is RuleCatalogErrorCode.INVALID_QUALITY_GATE


def test_disabled_rule_is_loaded(tmp_path: Path) -> None:
    _write_catalog(tmp_path, [_rule_dict(enabled=False)])
    catalog = _load(tmp_path)

    assert len(catalog.rules) == 1
    assert catalog.rules[0].definition.enabled is False
