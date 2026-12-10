"""Instrumentation tests for the M4 analysis use case."""

from __future__ import annotations

import pytest

from architecture_guardian.application.dto import LoadedArchitecture, WorkspaceSource
from architecture_guardian.application.exceptions import ArchitectureAnalysisError
from architecture_guardian.application.ports import Observability
from architecture_guardian.application.services import (
    AnalysisContextBuilder,
    AnalysisGroundingValidator,
    NullObservability,
    QualityGateEvaluator,
)
from architecture_guardian.application.use_cases import (
    AnalyzeArchitecture,
    EvaluateArchitecture,
)
from architecture_guardian.domain.analysis import (
    AnalysisErrorCode,
    AnalysisMetadata,
    AnalysisSource,
    AnalysisStatus,
    ArchitectureAnalysisReport,
    ArchitectureAnalysisRequest,
    ArchitectureRecommendation,
    ArchitectureRisk,
    EvidenceReference,
    OverallAssessment,
    RiskSeverity,
)
from architecture_guardian.domain.model import ArchitectureModel
from architecture_guardian.domain.rules.catalog import RuleCatalog
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.engine import RuleEngine
from architecture_guardian.domain.rules.enums import EvaluationStatus, Severity
from architecture_guardian.domain.rules.quality_gate import QualityGatePolicy
from architecture_guardian.domain.rules.report import EvaluationReport
from architecture_guardian.domain.rules.results import RuleResult
from architecture_guardian.infrastructure.observability import LangfuseObservability
from tests.unit.analysis.helpers import evaluation_report
from tests.unit.observability.helpers import (
    FakeClient,
    RecordedObservation,
    RecordingObservability,
    metadata_of,
)
from tests.unit.rules.helpers import definition


class FakeProvider:
    def __init__(
        self,
        report: ArchitectureAnalysisReport | None = None,
        error: Exception | None = None,
    ) -> None:
        self.report = report
        self.error = error

    async def analyze(self, request: ArchitectureAnalysisRequest) -> ArchitectureAnalysisReport:
        if self.error is not None:
            raise self.error
        if self.report is None:
            raise RuntimeError("No report configured")
        return self.report


class RaisingContextBuilder(AnalysisContextBuilder):
    def build(self, report: EvaluationReport) -> ArchitectureAnalysisRequest:
        raise ArchitectureAnalysisError(
            AnalysisErrorCode.AI_INSUFFICIENT_CONTEXT,
            "No usable context.",
        )


class RaisingGroundingValidator(AnalysisGroundingValidator):
    def validate(
        self,
        report: ArchitectureAnalysisReport,
        evaluation: EvaluationReport,
    ) -> ArchitectureAnalysisReport:
        raise RuntimeError("grounding boom")


def _metadata(*, with_tokens: bool = True) -> AnalysisMetadata:
    return AnalysisMetadata(
        provider="fake",
        model="fake-model",
        prompt_version="m4-v1",
        response_format="none",
        duration_ms=12,
        input_tokens=100 if with_tokens else None,
        output_tokens=50 if with_tokens else None,
        total_tokens=150 if with_tokens else None,
        reasoning_tokens=7 if with_tokens else None,
        finish_reason="stop",
        content_characters=500,
        max_output_tokens=16_000,
    )


def _completed_report(*, with_tokens: bool = True) -> ArchitectureAnalysisReport:
    risk = ArchitectureRisk(
        id="RISK-001",
        title="Risque",
        description="Description du risque",
        severity=RiskSeverity.HIGH,
        confidence=0.8,
        recommendation="Corriger",
        affected_element_ids=("api",),
        related_rule_ids=("SEC-001",),
        evidence=(
            EvidenceReference(
                source=AnalysisSource.M3_RULE_RESULT,
                description="Regle SEC-001 en echec",
                rule_id="SEC-001",
            ),
        ),
    )
    recommendation = ArchitectureRecommendation(
        id="REC-001",
        title="Recommandation",
        description="Description de la recommandation",
        priority=RiskSeverity.HIGH,
        related_risk_ids=("RISK-001",),
        related_rule_ids=("SEC-001",),
        affected_element_ids=("api",),
    )
    return ArchitectureAnalysisReport(
        status=AnalysisStatus.COMPLETED,
        summary="Synthese qualitative",
        overall_assessment=OverallAssessment.CONCERNS,
        risks=(risk,),
        recommendations=(recommendation,),
        metadata=_metadata(with_tokens=with_tokens),
    )


def _failed_report(code: AnalysisErrorCode) -> ArchitectureAnalysisReport:
    return ArchitectureAnalysisReport(
        status=AnalysisStatus.FAILED,
        summary="Analyse en echec",
        metadata=_metadata(),
        error_code=code,
        error_message="Analyse en echec",
    )


def _analysis_use_case(
    provider: FakeProvider,
    *,
    observability: Observability | None = None,
    context_builder: AnalysisContextBuilder | None = None,
    grounding_validator: AnalysisGroundingValidator | None = None,
    enabled: bool = True,
) -> AnalyzeArchitecture:
    return AnalyzeArchitecture(
        provider=provider,
        context_builder=context_builder or AnalysisContextBuilder(),
        grounding_validator=grounding_validator or AnalysisGroundingValidator(),
        enabled=enabled,
        observability=observability,
    )


class EvalRule:
    definition: RuleDefinition = definition(
        "descriptions_present",
        {"element_types": ["CONTAINER"]},
        rule_id="SEC-001",
        severity=Severity.HIGH,
    )

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        return RuleResult(
            rule_id="SEC-001",
            rule_name="Rule SEC-001",
            rule_version="1.0.0",
            status=EvaluationStatus.PASS,
            severity=Severity.HIGH,
            message="ok",
            description="Rule description",
            recommendation="Rule recommendation",
        )


class EvalLoader:
    async def load(self, source: WorkspaceSource) -> LoadedArchitecture:
        return LoadedArchitecture(
            source=source,
            workspace=evaluation_report().workspace,
            diagnostics=(),
            structurizr_version="2026.09.19",
        )


class EvalCatalogLoader:
    def load(self) -> RuleCatalog:
        return RuleCatalog(
            rules=(EvalRule(),),
            quality_gate=QualityGatePolicy(),
        )


def _evaluate_use_case(observability: Observability) -> EvaluateArchitecture:
    return EvaluateArchitecture(
        architecture_loader=EvalLoader(),
        rule_catalog_loader=EvalCatalogLoader(),
        rule_engine=RuleEngine(),
        quality_gate_evaluator=QualityGateEvaluator(),
        observability=observability,
    )


def _by_name(observability: RecordingObservability, name: str) -> RecordedObservation:
    matches = [
        observation for observation in observability.observations if observation.name == name
    ]
    assert len(matches) == 1, f"expected one {name!r} observation, got {len(matches)}"
    return matches[0]


async def test_standalone_hierarchy_contains_analysis_steps() -> None:
    observability = RecordingObservability()

    await _analysis_use_case(
        FakeProvider(_completed_report()),
        observability=observability,
    ).execute(evaluation_report())

    names = [observation.name for observation in observability.observations]
    assert names == [
        "architecture.analyze",
        "analysis.qualitative",
        "analysis.context",
        "analysis.generation",
        "analysis.grounding",
    ]
    assert _by_name(observability, "architecture.analyze").parent is None
    assert _by_name(observability, "analysis.qualitative").parent == "architecture.analyze"
    for step in ("analysis.context", "analysis.generation", "analysis.grounding"):
        assert _by_name(observability, step).parent == "analysis.qualitative"


async def test_combined_flow_nests_m3_and_m4_under_architecture_analyze() -> None:
    observability = RecordingObservability()

    with (
        observability.attributes(trace_name="architecture.analyze"),
        observability.observation("architecture.analyze"),
    ):
        evaluation = await _evaluate_use_case(observability).execute(
            WorkspaceSource("workspace.dsl")
        )
        await _analysis_use_case(
            FakeProvider(_completed_report()),
            observability=observability,
        ).execute(evaluation)

    assert _by_name(observability, "architecture.evaluate").parent == "architecture.analyze"
    assert _by_name(observability, "analysis.qualitative").parent == "architecture.analyze"
    for step in ("analysis.context", "analysis.generation", "analysis.grounding"):
        assert _by_name(observability, step).parent == "analysis.qualitative"


async def test_records_global_analysis_metadata() -> None:
    observability = RecordingObservability()

    report = await _analysis_use_case(
        FakeProvider(_completed_report()),
        observability=observability,
    ).execute(evaluation_report())

    qualitative = _by_name(observability, "analysis.qualitative")
    metadata = metadata_of(qualitative)
    assert report.status is AnalysisStatus.COMPLETED
    assert metadata["status"] == "success"
    assert metadata["analysis_status"] == "COMPLETED"
    assert metadata["provider"] == "fake"
    assert metadata["model"] == "fake-model"
    assert metadata["prompt_version"] == "m4-v1"
    assert metadata["risk_count"] == 1
    assert metadata["recommendation_count"] == 1
    assert metadata["grounded_risk_count"] == 1
    assert metadata["grounded_recommendation_count"] == 1
    assert metadata["overall_assessment"] == "CONCERNS"
    assert metadata["risk_confidence_min"] == 0.8
    assert metadata["risk_confidence_max"] == 0.8
    assert metadata["risk_confidence_avg"] == 0.8
    context_characters = metadata["context_characters"]
    assert isinstance(context_characters, int)
    assert context_characters > 0
    assert isinstance(metadata["duration_ms"], int)


async def test_generation_metadata_maps_available_tokens() -> None:
    observability = RecordingObservability()

    await _analysis_use_case(
        FakeProvider(_completed_report()),
        observability=observability,
    ).execute(evaluation_report())

    generation = _by_name(observability, "analysis.generation")
    assert generation.kind == "generation"
    metadata = metadata_of(generation)
    assert metadata["provider"] == "fake"
    assert metadata["model"] == "fake-model"
    assert metadata["prompt_version"] == "m4-v1"
    assert metadata["finish_reason"] == "stop"
    assert metadata["max_output_tokens"] == 16_000
    assert metadata["content_characters"] == 500
    assert generation.updates[-1]["usage_details"] == {
        "input_tokens": 100,
        "output_tokens": 50,
        "total_tokens": 150,
        "reasoning_tokens": 7,
    }


async def test_missing_tokens_are_not_invented() -> None:
    observability = RecordingObservability()

    await _analysis_use_case(
        FakeProvider(_completed_report(with_tokens=False)),
        observability=observability,
    ).execute(evaluation_report())

    generation = _by_name(observability, "analysis.generation")
    assert "usage_details" not in generation.updates[-1]
    metadata = metadata_of(generation)
    for key in ("input_tokens", "output_tokens", "total_tokens", "reasoning_tokens"):
        assert key not in metadata


async def test_provider_failure_is_recorded() -> None:
    observability = RecordingObservability()

    report = await _analysis_use_case(
        FakeProvider(_failed_report(AnalysisErrorCode.AI_TIMEOUT)),
        observability=observability,
    ).execute(evaluation_report())

    qualitative_metadata = metadata_of(_by_name(observability, "analysis.qualitative"))
    assert report.status is AnalysisStatus.FAILED
    assert qualitative_metadata["status"] == "error"
    assert qualitative_metadata["analysis_status"] == "FAILED"
    assert qualitative_metadata["error_code"] == "AI_TIMEOUT"
    generation_metadata = metadata_of(_by_name(observability, "analysis.generation"))
    assert generation_metadata["error_code"] == "AI_TIMEOUT"
    assert "analysis.grounding" not in {
        observation.name for observation in observability.observations
    }


async def test_provider_exception_is_recorded() -> None:
    observability = RecordingObservability()

    report = await _analysis_use_case(
        FakeProvider(
            error=ArchitectureAnalysisError(
                AnalysisErrorCode.AI_PROVIDER_UNAVAILABLE,
                "Provider unavailable.",
            )
        ),
        observability=observability,
    ).execute(evaluation_report())

    assert report.status is AnalysisStatus.FAILED
    generation = _by_name(observability, "analysis.generation")
    assert generation.updates[-1]["level"] == "ERROR"
    assert generation.updates[-1]["status_message"] == "AI_PROVIDER_UNAVAILABLE"


async def test_context_failure_is_recorded_without_generation_span() -> None:
    observability = RecordingObservability()

    report = await _analysis_use_case(
        FakeProvider(_completed_report()),
        observability=observability,
        context_builder=RaisingContextBuilder(),
    ).execute(evaluation_report())

    assert report.status is AnalysisStatus.SKIPPED
    context = _by_name(observability, "analysis.context")
    assert context.errors == [("AI_INSUFFICIENT_CONTEXT", "ArchitectureAnalysisError")]
    assert "analysis.generation" not in {
        observation.name for observation in observability.observations
    }
    assert "analysis.grounding" not in {
        observation.name for observation in observability.observations
    }


async def test_grounding_failure_is_recorded() -> None:
    observability = RecordingObservability()

    report = await _analysis_use_case(
        FakeProvider(_completed_report()),
        observability=observability,
        grounding_validator=RaisingGroundingValidator(),
    ).execute(evaluation_report())

    assert report.status is AnalysisStatus.FAILED
    assert report.error_code is AnalysisErrorCode.AI_UNEXPECTED_ERROR
    grounding = _by_name(observability, "analysis.grounding")
    assert grounding.errors == [("UNEXPECTED_ERROR", "RuntimeError")]


async def test_disabled_analysis_is_traced_without_steps() -> None:
    observability = RecordingObservability()

    report = await _analysis_use_case(
        FakeProvider(_completed_report()),
        observability=observability,
        enabled=False,
    ).execute(evaluation_report())

    assert report.status is AnalysisStatus.SKIPPED
    metadata = metadata_of(_by_name(observability, "analysis.qualitative"))
    assert metadata["status"] == "error"
    assert metadata["analysis_status"] == "SKIPPED"
    assert metadata["error_code"] == "AI_DISABLED"
    assert [observation.name for observation in observability.observations] == [
        "architecture.analyze",
        "analysis.qualitative",
    ]


async def test_no_sensitive_content_is_recorded() -> None:
    observability = RecordingObservability()

    await _analysis_use_case(
        FakeProvider(_completed_report()),
        observability=observability,
    ).execute(evaluation_report())

    serialized = repr(
        [
            (observation.name, observation.input, observation.metadata, observation.updates)
            for observation in observability.observations
        ]
    )
    for forbidden in (
        "do-not-send",
        "postgresql",
        "Lit et ecrit",
        "Workspace de test",
        "Synthese qualitative",
        "Description du risque",
    ):
        assert forbidden not in serialized
    for observation in observability.observations:
        assert observation.input is None


@pytest.mark.parametrize(
    "client",
    [
        FakeClient(fail_start=True),
        FakeClient(fail_update=True),
        FakeClient(fail_exit=True),
        FakeClient(fail_trace_id=True),
    ],
)
async def test_langfuse_adapter_failure_does_not_break_analysis(client: FakeClient) -> None:
    report = await _analysis_use_case(
        FakeProvider(_completed_report()),
        observability=LangfuseObservability(client),
    ).execute(evaluation_report())

    assert report.status is AnalysisStatus.COMPLETED
    assert len(report.risks) == 1


async def test_null_observability_keeps_m4_behavior() -> None:
    report = await _analysis_use_case(
        FakeProvider(_completed_report()),
        observability=NullObservability(),
    ).execute(evaluation_report())

    assert report.status is AnalysisStatus.COMPLETED
    assert len(report.recommendations) == 1
