"""Tests for application-owned grounding of AI references."""

from __future__ import annotations

from architecture_guardian.application.services import AnalysisGroundingValidator
from architecture_guardian.domain.analysis import (
    AnalysisErrorCode,
    AnalysisHypothesis,
    AnalysisMetadata,
    AnalysisObservation,
    AnalysisSource,
    AnalysisStatus,
    ArchitectureAnalysisReport,
    ArchitectureRecommendation,
    ArchitectureRisk,
    EvidenceReference,
    MissingInformation,
    OverallAssessment,
    RiskSeverity,
)
from architecture_guardian.domain.rules.enums import GateStatus
from tests.unit.analysis.helpers import evaluation_report


def _metadata() -> AnalysisMetadata:
    return AnalysisMetadata(
        provider="test",
        model="test",
        prompt_version="test",
        response_format="none",
    )


def _report(
    *,
    overall_assessment: OverallAssessment = OverallAssessment.CONCERNS,
    risks: tuple[ArchitectureRisk, ...] = (),
    recommendations: tuple[ArchitectureRecommendation, ...] = (),
    observations: tuple[AnalysisObservation, ...] = (),
    hypotheses: tuple[AnalysisHypothesis, ...] = (),
    missing_information: tuple[MissingInformation, ...] = (),
) -> ArchitectureAnalysisReport:
    return ArchitectureAnalysisReport(
        status=AnalysisStatus.COMPLETED,
        summary="Analyse",
        overall_assessment=overall_assessment,
        risks=risks,
        recommendations=recommendations,
        observations=observations,
        hypotheses=hypotheses,
        missing_information=missing_information,
        metadata=_metadata(),
    )


def _risk(
    *,
    risk_id: str = "RISK-001",
    element_ids: tuple[str, ...] = ("api",),
    rule_ids: tuple[str, ...] = ("SEC-001",),
    evidence: tuple[EvidenceReference, ...] | None = None,
    grounded: bool = False,
) -> ArchitectureRisk:
    return ArchitectureRisk(
        id=risk_id,
        title="Risque",
        description="Description",
        severity=RiskSeverity.HIGH,
        confidence=0.8,
        recommendation="Corriger",
        affected_element_ids=element_ids,
        related_rule_ids=rule_ids,
        evidence=evidence
        if evidence is not None
        else (
            EvidenceReference(
                source=AnalysisSource.M3_RULE_RESULT,
                description="Regle en echec",
                rule_id="SEC-001",
            ),
        ),
        grounded=grounded,
    )


def test_grounding_removes_unknown_references_and_keeps_valid_ones() -> None:
    risk = _risk(
        element_ids=("api", "ghost"),
        rule_ids=("SEC-001", "NOPE"),
        evidence=(
            EvidenceReference(
                source=AnalysisSource.MODEL_OBSERVATION,
                description="Element inconnu",
                element_id="ghost",
            ),
            EvidenceReference(
                source=AnalysisSource.MODEL_OBSERVATION,
                description="Element valide",
                element_id="api",
            ),
        ),
    )
    report = _report(risks=(risk,))

    grounded = AnalysisGroundingValidator().validate(report, evaluation_report())

    result = grounded.risks[0]
    assert result.affected_element_ids == ("api",)
    assert result.related_rule_ids == ("SEC-001",)
    assert len(result.evidence) == 1
    assert result.evidence[0].element_id == "api"
    assert result.grounded is True
    codes = {warning.code for warning in grounded.grounding_warnings}
    assert "UNKNOWN_ELEMENT" in codes
    assert "UNKNOWN_RULE" in codes


def test_grounding_marks_risk_ungrounded_when_no_valid_reference_remains() -> None:
    risk = _risk(
        element_ids=("ghost",),
        rule_ids=("NOPE",),
        evidence=(
            EvidenceReference(
                source=AnalysisSource.MODEL_OBSERVATION,
                description="Element inconnu",
                element_id="ghost",
            ),
        ),
        grounded=True,
    )
    report = _report(risks=(risk,))

    grounded = AnalysisGroundingValidator().validate(report, evaluation_report())

    assert grounded.risks[0].grounded is False
    assert any(
        warning.code == "UNGROUNDED_RISK" and warning.reference == "RISK-001"
        for warning in grounded.grounding_warnings
    )


def test_grounding_does_not_treat_ai_inference_as_a_reference() -> None:
    risk = _risk(
        element_ids=(),
        rule_ids=(),
        evidence=(
            EvidenceReference(
                source=AnalysisSource.AI_INFERENCE,
                description="Deduction sans reference",
            ),
        ),
    )
    report = _report(risks=(risk,))

    grounded = AnalysisGroundingValidator().validate(report, evaluation_report())

    assert grounded.risks[0].grounded is False
    assert any(warning.code == "UNGROUNDED_RISK" for warning in grounded.grounding_warnings)


def test_grounding_filters_recommendation_references() -> None:
    risk = _risk()
    recommendation = ArchitectureRecommendation(
        id="REC-001",
        title="Recommandation",
        description="Description",
        priority=RiskSeverity.MEDIUM,
        related_risk_ids=("RISK-001", "RISK-999"),
        related_rule_ids=("SEC-001", "NOPE"),
        affected_element_ids=("api", "ghost"),
        evidence=(
            EvidenceReference(
                source=AnalysisSource.M3_RULE_RESULT,
                description="Regle valide",
                rule_id="SEC-001",
            ),
        ),
    )
    report = _report(risks=(risk,), recommendations=(recommendation,))

    grounded = AnalysisGroundingValidator().validate(report, evaluation_report())

    result = grounded.recommendations[0]
    assert result.related_risk_ids == ("RISK-001",)
    assert result.related_rule_ids == ("SEC-001",)
    assert result.affected_element_ids == ("api",)
    assert result.grounded is True
    codes = {warning.code for warning in grounded.grounding_warnings}
    assert "UNKNOWN_RISK" in codes
    assert "UNKNOWN_RULE" in codes
    assert "UNKNOWN_ELEMENT" in codes


def test_grounding_filters_observations_hypotheses_and_missing_information() -> None:
    observation = AnalysisObservation(
        id="OBS-001",
        text="Observation",
        source=AnalysisSource.MODEL_OBSERVATION,
        element_ids=("api", "ghost"),
    )
    hypothesis = AnalysisHypothesis(
        id="HYP-001",
        text="Hypothese",
        rationale="Justification",
        element_ids=("ghost",),
    )
    missing = MissingInformation(
        id="MISS-001",
        description="Information",
        impact="Impact",
        rule_ids=("SEC-001", "NOPE"),
    )
    report = _report(
        observations=(observation,),
        hypotheses=(hypothesis,),
        missing_information=(missing,),
    )

    grounded = AnalysisGroundingValidator().validate(report, evaluation_report())

    assert grounded.observations[0].element_ids == ("api",)
    assert grounded.observations[0].grounded is True
    assert grounded.hypotheses[0].element_ids == ()
    assert grounded.hypotheses[0].grounded is False
    assert grounded.missing_information[0].rule_ids == ("SEC-001",)


def test_grounding_warns_when_assessment_contradicts_m3() -> None:
    report = _report(overall_assessment=OverallAssessment.SOUND)

    grounded = AnalysisGroundingValidator().validate(
        report,
        evaluation_report(gate_status=GateStatus.PASS),
    )

    assert any(
        warning.code == "ASSESSMENT_CONTRADICTS_M3" for warning in grounded.grounding_warnings
    )
    assert grounded.overall_assessment is OverallAssessment.SOUND


def test_grounding_does_not_reject_analysis_for_unknown_references() -> None:
    report = _report(risks=(_risk(element_ids=("ghost",)),))

    grounded = AnalysisGroundingValidator().validate(report, evaluation_report())

    assert grounded.status is AnalysisStatus.COMPLETED
    assert grounded.summary == report.summary


def test_grounding_leaves_non_completed_report_unchanged() -> None:
    report = ArchitectureAnalysisReport(
        status=AnalysisStatus.FAILED,
        summary="Echec",
        metadata=_metadata(),
        error_code=AnalysisErrorCode.AI_TIMEOUT,
        error_message="Timeout",
    )

    grounded = AnalysisGroundingValidator().validate(report, evaluation_report())

    assert grounded is report
