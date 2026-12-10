"""Shared fixtures for evaluation tests."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from architecture_guardian.domain.analysis import (
    AnalysisErrorCode,
    AnalysisMetadata,
    AnalysisSource,
    AnalysisStatus,
    ArchitectureAnalysisReport,
    ArchitectureRecommendation,
    ArchitectureRisk,
    EvidenceReference,
    OverallAssessment,
    RiskSeverity,
)
from architecture_guardian.evaluation.dataset import DatasetItemLike
from architecture_guardian.evaluation.models import (
    CaseMetadata,
    CasePayload,
    CaseResult,
    CaseStatus,
    DatasetCase,
    ExpectedPayload,
    ExpectedRisk,
    SyntheticArchitecture,
    SyntheticElement,
    SyntheticRelationship,
)


def make_case(
    *,
    case_id: str = "M4-001",
    scenario: str = "direct_database_access",
    description: str = "Le portail accède directement à la base.",
    elements: list[SyntheticElement] | None = None,
    relationships: list[SyntheticRelationship] | None = None,
    expected_risks: list[ExpectedRisk] | None = None,
    category: str = "direct_database_access",
) -> DatasetCase:
    payload = CasePayload(
        case_id=case_id,
        scenario=scenario,
        description=description,
        architecture=SyntheticArchitecture(
            elements=elements
            if elements is not None
            else [
                SyntheticElement(id="portal", name="Portail", type="Software System"),
                SyntheticElement(id="database", name="Base", type="Database"),
            ],
            relationships=relationships
            if relationships is not None
            else [
                SyntheticRelationship(
                    source="portal",
                    destination="database",
                    description="Accès direct aux données",
                )
            ],
        ),
    )
    expected = ExpectedPayload(
        expected_risks=expected_risks
        if expected_risks is not None
        else [
            ExpectedRisk(
                title="Accès direct du portail à la base de données",
                category="architecture",
                evidence="portal -> database",
                severity="HIGH",
                recommendation="Introduire une couche API.",
            )
        ],
        expected_severity="HIGH",
        grounding_required=True,
        expected_risk_count=(len(expected_risks) if expected_risks is not None else 1),
    )
    return DatasetCase(
        item_id=f"item-{case_id}",
        payload=payload,
        expected=expected,
        metadata=CaseMetadata(category=category),
    )


def make_report(
    *,
    title: str = "Accès direct à la base de données",
    severity: RiskSeverity = RiskSeverity.HIGH,
    grounded: bool = True,
    recommendation: str = "Introduire une couche API dédiée.",
    element_ids: tuple[str, ...] = ("portal", "database"),
    relationship_ids: tuple[str, ...] = (),
) -> ArchitectureAnalysisReport:
    evidence = EvidenceReference(
        source=AnalysisSource.MODEL_OBSERVATION,
        description="portal -> database",
        element_id="portal",
    )
    return ArchitectureAnalysisReport(
        status=AnalysisStatus.COMPLETED,
        summary="Synthèse",
        overall_assessment=OverallAssessment.CONCERNS,
        risks=(
            ArchitectureRisk(
                id="RISK-001",
                title=title,
                description="Description du risque.",
                severity=severity,
                confidence=0.8,
                recommendation=recommendation,
                affected_element_ids=element_ids,
                affected_relationship_ids=relationship_ids,
                evidence=(evidence,),
                grounded=grounded,
            ),
        ),
        recommendations=(
            ArchitectureRecommendation(
                id="REC-001",
                title="Recommandation",
                description="Description de la recommandation.",
                priority=RiskSeverity.HIGH,
                related_risk_ids=("RISK-001",),
                affected_element_ids=element_ids,
                grounded=True,
            ),
        ),
        metadata=AnalysisMetadata(
            provider="fake",
            model="fake-model",
            prompt_version="m4-v1",
            response_format="none",
            duration_ms=12,
            input_tokens=10,
            output_tokens=5,
            total_tokens=15,
            context_characters=100,
        ),
    )


def make_provider_failure_report() -> ArchitectureAnalysisReport:
    return ArchitectureAnalysisReport(
        status=AnalysisStatus.FAILED,
        summary="La reponse du fournisseur IA contient des references ou des champs invalides.",
        metadata=AnalysisMetadata(
            provider="opencode_go",
            model="deepseek-v4.1-flash",
            prompt_version="m4-v1",
            response_format="none",
            duration_ms=84_742,
            input_tokens=2_422,
            output_tokens=7_365,
            total_tokens=9_787,
            finish_reason="stop",
            content_characters=12_345,
            max_output_tokens=16_000,
        ),
        error_code=AnalysisErrorCode.AI_INVALID_RESPONSE,
        error_message=(
            "La reponse du fournisseur IA contient des references ou des champs invalides. "
            '[diagnostic={"code": "DOMAIN_EVIDENCE_M3_RULE_ID_REQUIRED", '
            '"stage": "domain", "fields": ["evidence.rule_id"]}]'
        ),
    )


def make_result(
    *,
    case_id: str = "M4-001",
    status: CaseStatus = CaseStatus.COMPLETED,
    report: ArchitectureAnalysisReport | None = None,
) -> CaseResult:
    if status is CaseStatus.COMPLETED:
        from architecture_guardian.evaluation.models import CaseAnalysis

        analysis = CaseAnalysis.from_report(report or make_report())
    else:
        analysis = None
    return CaseResult(
        case_id=case_id,
        status=status,
        duration_ms=5,
        error_code=None if status is CaseStatus.COMPLETED else "AI_TIMEOUT",
        analysis=analysis,
    )


class FakeDatasetItem:
    def __init__(
        self,
        *,
        item_id: str,
        input: object,
        expected_output: object,
        metadata: object,
        status: str = "ACTIVE",
    ) -> None:
        self.id = item_id
        self.status: object = status
        self.input = input
        self.expected_output = expected_output
        self.metadata = metadata


class FakeDataset:
    def __init__(self, items: list[FakeDatasetItem]) -> None:
        self.name = "architecture-guardian-evaluation-v1"
        self.items: Sequence[DatasetItemLike] = list(items)
        self.updated_at = datetime(2026, 12, 10, tzinfo=UTC)
        self.run_kwargs: dict[str, object] = {}
        self.run_items: Sequence[DatasetItemLike] | None = None
        self.run_result: object | None = None

    def run_experiment(
        self,
        *,
        items: Sequence[DatasetItemLike] | None = None,
        **kwargs: Any,
    ) -> Any:
        self.run_kwargs = dict(kwargs)
        self.run_items = items
        if self.run_result is not None:
            return self.run_result
        return FakeExperimentResult()


class FakeExperimentResult:
    def __init__(self) -> None:
        self.name = "architecture-guardian-m4-evaluation"
        self.run_name = "run-1"
        self.experiment_id = "experiment-1"
        self.experiment_url = "https://cloud.langfuse.com/experiment/1"
        self.item_results: list[object] = []
        self.run_evaluations: list[object] = []


class FakeAnalyze:
    def __init__(self, report: ArchitectureAnalysisReport | None = None) -> None:
        self.report = report or make_report()
        self.evaluations: list[object] = []
        self.error: Exception | None = None

    async def execute(
        self,
        evaluation: object,
        *,
        enabled: bool = True,
    ) -> ArchitectureAnalysisReport:
        self.evaluations.append(evaluation)
        if self.error is not None:
            raise self.error
        return self.report


class FakeJudge:
    def __init__(self, *, score: float = 4.0, error: Exception | None = None) -> None:
        self.score_value = score
        self.error = error
        self.calls: list[str] = []

    async def score(self, *, expected_risk: object, actual_risk: object, case_id: str) -> Any:
        self.calls.append(case_id)
        if self.error is not None:
            raise self.error

        return SimpleNamespace(
            score=self.score_value,
            justification="Recommandation pertinente et actionnable.",
        )


def run_async(coroutine: Any) -> Any:
    return asyncio.run(coroutine)


def wrapped_case(
    case: DatasetCase,
) -> tuple[Mapping[str, object], Mapping[str, object], Mapping[str, object]]:
    return (
        {"input": case.payload.model_dump()},
        {"expected_output": case.expected.model_dump()},
        {"metadata": case.metadata.model_dump()},
    )
