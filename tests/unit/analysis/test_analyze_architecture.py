"""Tests for the optional analysis use case and M3/M4 isolation."""

from __future__ import annotations

from dataclasses import replace

from architecture_guardian.application.exceptions import ArchitectureAnalysisError
from architecture_guardian.application.services import (
    AnalysisContextBuilder,
    AnalysisContextLimits,
    AnalysisGroundingValidator,
)
from architecture_guardian.application.use_cases import AnalyzeArchitecture
from architecture_guardian.domain.analysis import (
    AnalysisErrorCode,
    AnalysisMetadata,
    AnalysisSource,
    AnalysisStatus,
    ArchitectureAnalysisReport,
    ArchitectureAnalysisRequest,
    ArchitectureRisk,
    EvidenceReference,
    OverallAssessment,
    RiskSeverity,
)
from architecture_guardian.domain.rules.report import EvaluationReport
from architecture_guardian.infrastructure.ai import (
    DisabledArchitectureAnalysisProvider,
    MockArchitectureAnalysisProvider,
)
from tests.unit.analysis.helpers import evaluation_report


class FakeProvider:
    def __init__(
        self,
        report: ArchitectureAnalysisReport | None = None,
        error: Exception | None = None,
    ) -> None:
        self.report = report
        self.error = error
        self.request: ArchitectureAnalysisRequest | None = None
        self.calls = 0

    async def analyze(self, request: ArchitectureAnalysisRequest) -> ArchitectureAnalysisReport:
        self.calls += 1
        self.request = request
        if self.error is not None:
            raise self.error
        if self.report is None:
            raise RuntimeError("No report configured")
        return self.report


def _metadata() -> AnalysisMetadata:
    return AnalysisMetadata(
        provider="fake",
        model="fake-model",
        prompt_version="test",
        response_format="none",
        context_characters=999,
    )


def _completed_report(
    *,
    risks: tuple[ArchitectureRisk, ...] = (),
) -> ArchitectureAnalysisReport:
    return ArchitectureAnalysisReport(
        status=AnalysisStatus.COMPLETED,
        summary="Analyse fake",
        overall_assessment=OverallAssessment.CONCERNS,
        risks=risks,
        metadata=_metadata(),
    )


def _failed_report(code: AnalysisErrorCode) -> ArchitectureAnalysisReport:
    return ArchitectureAnalysisReport(
        status=AnalysisStatus.FAILED,
        summary="Analyse fake en echec",
        metadata=_metadata(),
        error_code=code,
        error_message="Analyse fake en echec",
    )


class RaisingContextBuilder(AnalysisContextBuilder):
    def build(self, report: EvaluationReport) -> ArchitectureAnalysisRequest:
        raise RuntimeError("context boom")


class RaisingGroundingValidator(AnalysisGroundingValidator):
    def validate(
        self,
        report: ArchitectureAnalysisReport,
        evaluation: EvaluationReport,
    ) -> ArchitectureAnalysisReport:
        raise RuntimeError("grounding boom")


def _use_case(
    provider: FakeProvider
    | DisabledArchitectureAnalysisProvider
    | MockArchitectureAnalysisProvider,
    *,
    limits: AnalysisContextLimits | None = None,
    context_builder: AnalysisContextBuilder | None = None,
    grounding_validator: AnalysisGroundingValidator | None = None,
    enabled: bool = True,
) -> AnalyzeArchitecture:
    return AnalyzeArchitecture(
        provider=provider,
        context_builder=context_builder or AnalysisContextBuilder(limits),
        grounding_validator=grounding_validator or AnalysisGroundingValidator(),
        enabled=enabled,
    )


async def test_disabled_use_case_short_circuits_without_context_or_provider() -> None:
    provider = FakeProvider(_completed_report())

    report = await _use_case(provider, enabled=False).execute(evaluation_report())

    assert report.status is AnalysisStatus.SKIPPED
    assert report.error_code is AnalysisErrorCode.AI_DISABLED
    assert report.metadata.provider == "disabled"
    assert report.metadata.context_characters == 0
    assert provider.calls == 0


async def test_disabled_provider_returns_skipped_and_keeps_m3() -> None:
    evaluation = evaluation_report()
    before = evaluation

    report = await _use_case(DisabledArchitectureAnalysisProvider()).execute(evaluation)

    assert report.status is AnalysisStatus.SKIPPED
    assert report.error_code is AnalysisErrorCode.AI_DISABLED
    assert report.metadata.context_characters == 0
    assert evaluation is before
    assert evaluation.quality_gate.status.value == "PASS"


async def test_per_call_disable_returns_skipped_without_calling_provider() -> None:
    provider = FakeProvider(_completed_report())

    report = await _use_case(provider).execute(evaluation_report(), enabled=False)

    assert report.status is AnalysisStatus.SKIPPED
    assert report.error_code is AnalysisErrorCode.AI_DISABLED
    assert report.metadata.context_characters == 0
    assert provider.calls == 0


async def test_per_call_enable_does_not_override_global_disable() -> None:
    provider = FakeProvider(_completed_report())

    report = await _use_case(provider, enabled=False).execute(
        evaluation_report(),
        enabled=True,
    )

    assert report.status is AnalysisStatus.SKIPPED
    assert report.error_code is AnalysisErrorCode.AI_DISABLED
    assert provider.calls == 0


async def test_mock_provider_completes_and_grounds_risks() -> None:
    report = await _use_case(MockArchitectureAnalysisProvider()).execute(evaluation_report())

    assert report.status is AnalysisStatus.COMPLETED
    assert report.risks
    assert all(risk.grounded for risk in report.risks)
    assert all(recommendation.grounded for recommendation in report.recommendations)
    assert report.metadata.context_characters > 0
    assert report.metadata.provider == "mock"


async def test_provider_receives_bounded_context_with_m3_results() -> None:
    provider = FakeProvider(_completed_report())
    evaluation = evaluation_report()

    await _use_case(provider).execute(evaluation)

    assert provider.calls == 1
    assert provider.request is not None
    assert provider.request.workspace_name == evaluation.workspace.name
    assert {result.rule_id for result in provider.request.rule_results} == {
        "SEC-001",
        "DB-001",
        "DOC-001",
    }
    assert provider.request.context_characters > 0


async def test_context_metadata_is_trusted_from_application() -> None:
    provider = FakeProvider(_completed_report())

    report = await _use_case(provider).execute(evaluation_report())

    assert provider.request is not None
    assert report.metadata.context_characters == provider.request.context_characters
    assert report.metadata.context_characters != 999
    assert report.context_warnings == provider.request.warnings


async def test_provider_error_is_isolated() -> None:
    evaluation = evaluation_report()
    provider = FakeProvider(
        error=ArchitectureAnalysisError(
            AnalysisErrorCode.AI_TIMEOUT,
            "Le fournisseur IA n'a pas repondu.",
        )
    )

    report = await _use_case(provider).execute(evaluation)

    assert report.status is AnalysisStatus.FAILED
    assert report.error_code is AnalysisErrorCode.AI_TIMEOUT
    assert report.metadata.context_characters > 0
    assert evaluation.quality_gate.status.value == "PASS"


async def test_not_configured_keeps_zero_context_characters() -> None:
    provider = FakeProvider(_failed_report(AnalysisErrorCode.AI_NOT_CONFIGURED))

    report = await _use_case(provider).execute(evaluation_report())

    assert report.status is AnalysisStatus.FAILED
    assert report.error_code is AnalysisErrorCode.AI_NOT_CONFIGURED
    assert report.metadata.context_characters == 0


async def test_unexpected_provider_error_is_isolated() -> None:
    provider = FakeProvider(error=RuntimeError("boom"))

    report = await _use_case(provider).execute(evaluation_report())

    assert report.status is AnalysisStatus.FAILED
    assert report.error_code is AnalysisErrorCode.AI_UNEXPECTED_ERROR


async def test_context_builder_error_is_isolated() -> None:
    provider = FakeProvider(_completed_report())

    report = await _use_case(
        provider,
        context_builder=RaisingContextBuilder(),
    ).execute(evaluation_report())

    assert report.status is AnalysisStatus.FAILED
    assert report.error_code is AnalysisErrorCode.AI_UNEXPECTED_ERROR
    assert provider.calls == 0


async def test_grounding_error_is_isolated() -> None:
    provider = FakeProvider(_completed_report())

    report = await _use_case(
        provider,
        grounding_validator=RaisingGroundingValidator(),
    ).execute(evaluation_report())

    assert report.status is AnalysisStatus.FAILED
    assert report.error_code is AnalysisErrorCode.AI_UNEXPECTED_ERROR


async def test_context_too_large_returns_failed_without_calling_provider() -> None:
    provider = FakeProvider(_completed_report())

    report = await _use_case(
        provider,
        limits=AnalysisContextLimits(max_input_chars=1),
    ).execute(evaluation_report())

    assert report.status is AnalysisStatus.FAILED
    assert report.error_code is AnalysisErrorCode.AI_CONTEXT_TOO_LARGE
    assert provider.calls == 0


async def test_empty_workspace_returns_skipped() -> None:
    from architecture_guardian.domain.model import ArchitectureModel
    from architecture_guardian.domain.rules.report import (
        EvaluationSummary,
        compute_global_status,
    )

    report = evaluation_report()
    empty = replace(
        report,
        workspace=replace(
            report.workspace,
            model=ArchitectureModel(elements=(), relationships=(), views=()),
        ),
        results=(),
        summary=EvaluationSummary.from_results(()),
        global_status=compute_global_status(()),
    )
    provider = FakeProvider(_completed_report())

    analysis = await _use_case(provider).execute(empty)

    assert analysis.status is AnalysisStatus.SKIPPED
    assert analysis.error_code is AnalysisErrorCode.AI_INSUFFICIENT_CONTEXT
    assert provider.calls == 0


async def test_grounding_is_applied_to_completed_provider_report() -> None:
    risk = ArchitectureRisk(
        id="RISK-001",
        title="Risque",
        description="Description",
        severity=RiskSeverity.HIGH,
        confidence=0.8,
        recommendation="Corriger",
        affected_element_ids=("ghost",),
        evidence=(
            EvidenceReference(
                source=AnalysisSource.MODEL_OBSERVATION,
                description="Element inconnu",
                element_id="ghost",
            ),
        ),
        grounded=True,
    )
    provider = FakeProvider(_completed_report(risks=(risk,)))

    report = await _use_case(provider).execute(evaluation_report())

    assert report.risks[0].grounded is False
    assert any(warning.code == "UNGROUNDED_RISK" for warning in report.grounding_warnings)
