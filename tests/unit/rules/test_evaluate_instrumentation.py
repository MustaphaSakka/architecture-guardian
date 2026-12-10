"""Instrumentation tests for the M3 evaluation use case."""

from __future__ import annotations

import pytest

from architecture_guardian.application.dto import LoadedArchitecture, WorkspaceSource
from architecture_guardian.application.exceptions import RuleCatalogError, RuleCatalogErrorCode
from architecture_guardian.application.ports import ArchitectureLoader, Observability
from architecture_guardian.application.services import NullObservability, QualityGateEvaluator
from architecture_guardian.application.use_cases import EvaluateArchitecture
from architecture_guardian.domain.model import ArchitectureModel, Workspace
from architecture_guardian.domain.rules.catalog import RuleCatalog
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.engine import RuleEngine
from architecture_guardian.domain.rules.enums import EvaluationStatus, Severity
from architecture_guardian.domain.rules.quality_gate import QualityGatePolicy
from architecture_guardian.domain.rules.results import RuleResult
from architecture_guardian.infrastructure.observability import LangfuseObservability
from tests.unit.observability.helpers import (
    FakeClient,
    RecordedObservation,
    RecordingObservability,
    metadata_of,
)
from tests.unit.rules.helpers import definition, map_fixture


class FakeArchitectureLoader:
    def __init__(self, model: ArchitectureModel, *, workspace_id: str | None = "1") -> None:
        self._model = model
        self._workspace_id = workspace_id

    async def load(self, source: WorkspaceSource) -> LoadedArchitecture:
        return LoadedArchitecture(
            source=source,
            workspace=Workspace(
                id=self._workspace_id,
                name="Test workspace",
                description="Test workspace description",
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
    ) -> None:
        self._definition = rule_definition
        self._status = status

    @property
    def definition(self) -> RuleDefinition:
        return self._definition

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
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


class FailingLoader:
    async def load(self, source: WorkspaceSource) -> LoadedArchitecture:
        raise RuntimeError("loader failure")


def _catalog(
    *,
    status: EvaluationStatus = EvaluationStatus.PASS,
    severity: Severity = Severity.LOW,
    enabled: bool = True,
) -> RuleCatalog:
    return RuleCatalog(
        rules=(
            FakeRule(
                definition(
                    "descriptions_present",
                    {"element_types": ["CONTAINER"]},
                    rule_id="TST-001",
                    severity=severity,
                    enabled=enabled,
                ),
                status=status,
            ),
        ),
        quality_gate=QualityGatePolicy(
            blocking_severities=frozenset({Severity.CRITICAL}),
        ),
    )


def _use_case(
    *,
    catalog: RuleCatalog | None = None,
    observability: Observability | None = None,
    loader: ArchitectureLoader | None = None,
    workspace_id: str | None = "1",
) -> EvaluateArchitecture:
    return EvaluateArchitecture(
        architecture_loader=loader
        if loader is not None
        else FakeArchitectureLoader(map_fixture("complete.json"), workspace_id=workspace_id),
        rule_catalog_loader=FakeCatalogLoader(catalog or _catalog()),
        rule_engine=RuleEngine(),
        quality_gate_evaluator=QualityGateEvaluator(),
        observability=observability,
    )


def _evaluate_observation(observability: RecordingObservability) -> RecordedObservation:
    assert len(observability.observations) == 1
    return observability.observations[0]


async def test_creates_architecture_evaluate_observation() -> None:
    observability = RecordingObservability()

    await _use_case(observability=observability).execute(WorkspaceSource("workspace.dsl"))

    observation = _evaluate_observation(observability)
    assert observation.name == "architecture.evaluate"
    assert observation.kind == "span"


async def test_records_expected_metadata() -> None:
    observability = RecordingObservability()

    report = await _use_case(observability=observability).execute(WorkspaceSource("workspace.dsl"))

    observation = _evaluate_observation(observability)
    metadata = metadata_of(observation)
    assert metadata["status"] == "success"
    assert metadata["workspace_id"] == "1"
    assert metadata["element_count"] == len(report.workspace.model.elements)
    assert metadata["relationship_count"] == len(report.workspace.model.relationships)
    assert metadata["rules_evaluated"] == 1
    assert metadata["rules_passed"] == 1
    assert metadata["rules_failed"] == 0
    assert metadata["quality_gate_status"] == "PASS"
    assert metadata["global_status"] == "PASS"
    assert isinstance(metadata["duration_ms"], int)
    assert metadata["duration_ms"] >= 0


async def test_records_fail_status() -> None:
    observability = RecordingObservability()

    report = await _use_case(
        catalog=_catalog(status=EvaluationStatus.FAIL, severity=Severity.CRITICAL),
        observability=observability,
    ).execute(WorkspaceSource("workspace.dsl"))

    metadata = metadata_of(_evaluate_observation(observability))
    assert report.quality_gate.status.value == "FAIL"
    assert metadata["status"] == "success"
    assert metadata["quality_gate_status"] == "FAIL"
    assert metadata["global_status"] == "FAIL"
    assert metadata["rules_failed"] == 1


async def test_business_exception_is_propagated_and_recorded() -> None:
    observability = RecordingObservability()

    with pytest.raises(RuleCatalogError) as error:
        await _use_case(
            catalog=_catalog(enabled=False),
            observability=observability,
        ).execute(WorkspaceSource("workspace.dsl"))

    assert error.value.code is RuleCatalogErrorCode.NO_ENABLED_RULES
    observation = _evaluate_observation(observability)
    assert observation.errors == [("NO_ENABLED_RULES", "RuleCatalogError")]
    assert metadata_of(observation)["status"] == "error"


async def test_unexpected_exception_is_recorded() -> None:
    observability = RecordingObservability()

    with pytest.raises(RuntimeError, match="loader failure"):
        await _use_case(
            observability=observability,
            loader=FailingLoader(),
        ).execute(WorkspaceSource("workspace.dsl"))

    observation = _evaluate_observation(observability)
    assert observation.errors == [("UNEXPECTED_ERROR", "RuntimeError")]
    assert metadata_of(observation)["status"] == "error"


@pytest.mark.parametrize(
    "client",
    [
        FakeClient(fail_start=True),
        FakeClient(fail_update=True),
        FakeClient(fail_exit=True),
    ],
)
async def test_langfuse_adapter_failure_does_not_break_evaluation(client: FakeClient) -> None:
    report = await _use_case(
        observability=LangfuseObservability(client),
    ).execute(WorkspaceSource("workspace.dsl"))

    assert report.summary.rules_evaluated == 1
    assert report.quality_gate.status.value == "PASS"


async def test_null_observability_keeps_m3_behavior() -> None:
    report = await _use_case(observability=NullObservability()).execute(
        WorkspaceSource("workspace.dsl")
    )

    assert report.summary.rules_evaluated == 1
    assert report.summary.passed == 1
    assert report.global_status.value == "PASS"


async def test_workspace_id_is_omitted_when_absent() -> None:
    observability = RecordingObservability()

    await _use_case(observability=observability, workspace_id=None).execute(
        WorkspaceSource("workspace.dsl")
    )

    assert "workspace_id" not in metadata_of(_evaluate_observation(observability))


async def test_workspace_id_with_unsafe_characters_is_omitted() -> None:
    observability = RecordingObservability()

    await _use_case(
        observability=observability,
        workspace_id="customer secret id",
    ).execute(WorkspaceSource("workspace.dsl"))

    assert "workspace_id" not in metadata_of(_evaluate_observation(observability))


async def test_no_sensitive_content_is_recorded() -> None:
    observability = RecordingObservability()

    await _use_case(observability=observability).execute(WorkspaceSource("workspace.dsl"))

    observation = _evaluate_observation(observability)
    assert observation.input is None
    serialized = repr(observation.metadata) + repr(observation.updates)
    assert "workspace.dsl" not in serialized
    assert "Test workspace" not in serialized
    assert "Element description" not in serialized
    assert "Relationship description" not in serialized
    assert "description" not in metadata_of(observation)
