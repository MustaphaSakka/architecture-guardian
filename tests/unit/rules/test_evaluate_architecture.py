"""Tests for the evaluate-architecture use case."""

from __future__ import annotations

import pytest

from architecture_guardian.application.dto import LoadedArchitecture, WorkspaceSource
from architecture_guardian.application.exceptions import RuleCatalogError, RuleCatalogErrorCode
from architecture_guardian.application.services import QualityGateEvaluator
from architecture_guardian.application.use_cases import EvaluateArchitecture
from architecture_guardian.domain.model import ArchitectureModel, Workspace
from architecture_guardian.domain.rules.catalog import RuleCatalog
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.engine import RuleEngine
from architecture_guardian.domain.rules.enums import EvaluationStatus, Severity
from architecture_guardian.domain.rules.quality_gate import QualityGatePolicy
from architecture_guardian.domain.rules.results import RuleResult
from tests.unit.rules.helpers import definition, map_fixture


class FakeArchitectureLoader:
    def __init__(self, model: ArchitectureModel) -> None:
        self._model = model

    async def load(self, source: WorkspaceSource) -> LoadedArchitecture:
        return LoadedArchitecture(
            source=source,
            workspace=Workspace(
                id="1",
                name="Test workspace",
                description="Test",
                model=self._model,
            ),
            diagnostics=(),
            structurizr_version="2026.09.19",
        )


class FakeCatalogLoader:
    def __init__(self, catalog: RuleCatalog) -> None:
        self._catalog = catalog

    def load(self) -> RuleCatalog:
        return self._catalog


class FakeRule:
    def __init__(
        self,
        rule_definition: RuleDefinition,
        *,
        status: EvaluationStatus = EvaluationStatus.PASS,
        raise_error: bool = False,
    ) -> None:
        self._definition = rule_definition
        self._status = status
        self._raise_error = raise_error

    @property
    def definition(self) -> RuleDefinition:
        return self._definition

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        if self._raise_error:
            raise RuntimeError("boom")
        return RuleResult(
            rule_id=self._definition.id,
            rule_name=self._definition.name,
            rule_version=self._definition.version,
            status=self._status,
            severity=self._definition.severity,
            message="Rule message",
            description=self._definition.description,
            recommendation=self._definition.recommendation,
        )


def _use_case(
    catalog: RuleCatalog,
    *,
    model: ArchitectureModel | None = None,
) -> EvaluateArchitecture:
    return EvaluateArchitecture(
        architecture_loader=FakeArchitectureLoader(model or map_fixture("complete.json")),
        rule_catalog_loader=FakeCatalogLoader(catalog),
        rule_engine=RuleEngine(),
        quality_gate_evaluator=QualityGateEvaluator(),
    )


async def test_evaluates_enabled_rules_and_reports_disabled_rules() -> None:
    enabled_definition = definition(
        "descriptions_present",
        {"element_types": ["CONTAINER"]},
        rule_id="TST-001",
    )
    disabled_definition = definition(
        "descriptions_present",
        {"element_types": ["CONTAINER"]},
        rule_id="TST-002",
        enabled=False,
    )
    catalog = RuleCatalog(
        rules=(
            FakeRule(enabled_definition),
            FakeRule(disabled_definition),
        ),
        quality_gate=QualityGatePolicy(
            blocking_severities=frozenset({Severity.CRITICAL, Severity.HIGH})
        ),
    )

    report = await _use_case(catalog).execute(WorkspaceSource("workspace.dsl"))

    assert report.summary.rules_evaluated == 1
    assert report.summary.passed == 1
    assert report.disabled_rule_ids == ("TST-002",)
    assert report.global_status.value == "PASS"
    assert report.quality_gate.status.value == "PASS"


async def test_no_enabled_rules_is_rejected() -> None:
    disabled_definition = definition(
        "descriptions_present",
        {"element_types": ["CONTAINER"]},
        rule_id="TST-002",
        enabled=False,
    )
    catalog = RuleCatalog(
        rules=(FakeRule(disabled_definition),),
        quality_gate=QualityGatePolicy(),
    )

    with pytest.raises(RuleCatalogError) as error:
        await _use_case(catalog).execute(WorkspaceSource("workspace.dsl"))

    assert error.value.code is RuleCatalogErrorCode.NO_ENABLED_RULES


async def test_rule_error_blocks_quality_gate() -> None:
    rule_definition = definition(
        "descriptions_present",
        {"element_types": ["CONTAINER"]},
        rule_id="TST-001",
        severity=Severity.LOW,
    )
    catalog = RuleCatalog(
        rules=(FakeRule(rule_definition, raise_error=True),),
        quality_gate=QualityGatePolicy(blocking_severities=frozenset()),
    )

    report = await _use_case(catalog).execute(WorkspaceSource("workspace.dsl"))

    assert report.summary.errors == 1
    assert report.global_status.value == "FAIL"
    assert report.quality_gate.status.value == "FAIL"
