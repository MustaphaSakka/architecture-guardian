"""Deterministic, network-free mock analysis provider."""

from __future__ import annotations

from architecture_guardian.application.services.analysis_payload import (
    analysis_request_characters,
)
from architecture_guardian.domain.analysis import (
    AnalysisHypothesis,
    AnalysisMetadata,
    AnalysisObservation,
    AnalysisRuleContext,
    AnalysisSource,
    AnalysisStatus,
    ArchitectureAnalysisReport,
    ArchitectureAnalysisRequest,
    ArchitectureRecommendation,
    ArchitectureRisk,
    EvidenceReference,
    MissingInformation,
    OverallAssessment,
    RiskSeverity,
)
from architecture_guardian.domain.rules.enums import EvaluationStatus, Severity

_SEVERITY_MAP = {
    Severity.INFO: RiskSeverity.LOW,
    Severity.LOW: RiskSeverity.LOW,
    Severity.MEDIUM: RiskSeverity.MEDIUM,
    Severity.HIGH: RiskSeverity.HIGH,
    Severity.CRITICAL: RiskSeverity.CRITICAL,
}
_SEVERITY_RANK = {
    RiskSeverity.LOW: 0,
    RiskSeverity.MEDIUM: 1,
    RiskSeverity.HIGH: 2,
    RiskSeverity.CRITICAL: 3,
}


class MockArchitectureAnalysisProvider:
    """Produce a reproducible analysis derived only from the M3 context.

    The mock never calls a network service. It is the reference provider for
    tests and for demonstrations that must run without an API key.
    """

    async def analyze(self, request: ArchitectureAnalysisRequest) -> ArchitectureAnalysisReport:
        problem_rules = tuple(
            result
            for result in request.rule_results
            if result.status in {EvaluationStatus.FAIL, EvaluationStatus.ERROR}
        )
        inconclusive_rules = tuple(
            result
            for result in request.rule_results
            if result.status is EvaluationStatus.INCONCLUSIVE
        )
        passing_rules = tuple(
            result for result in request.rule_results if result.status is EvaluationStatus.PASS
        )

        risks = tuple(
            self._risk(index, result) for index, result in enumerate(problem_rules, start=1)
        )
        recommendations = tuple(
            self._recommendation(index, result, risk)
            for index, (result, risk) in enumerate(
                zip(problem_rules, risks, strict=True),
                start=1,
            )
        )
        observations = tuple(
            AnalysisObservation(
                id=f"MOCK-OBS-{index:03d}",
                text=f"La regle {result.rule_id} est satisfaite.",
                source=AnalysisSource.M3_RULE_RESULT,
                rule_ids=(result.rule_id,),
            )
            for index, result in enumerate(passing_rules, start=1)
        )
        missing_information = tuple(
            MissingInformation(
                id=f"MOCK-MISS-{index:03d}",
                description=result.message,
                impact="L'analyse qualitative reste partielle sur ce point.",
                rule_ids=(result.rule_id,),
            )
            for index, result in enumerate(inconclusive_rules, start=1)
        )
        hypotheses = tuple(
            AnalysisHypothesis(
                id=f"MOCK-HYP-{index:03d}",
                text=f"L'absence d'information sur {result.rule_id} pourrait masquer un risque.",
                rationale="Le moteur M3 ne peut pas conclure avec les informations disponibles.",
                rule_ids=(result.rule_id,),
            )
            for index, result in enumerate(inconclusive_rules, start=1)
        )

        return ArchitectureAnalysisReport(
            status=AnalysisStatus.COMPLETED,
            summary=self._summary(len(risks), len(inconclusive_rules)),
            overall_assessment=self._assessment(problem_rules, inconclusive_rules),
            risks=risks,
            recommendations=recommendations,
            observations=observations,
            hypotheses=hypotheses,
            missing_information=missing_information,
            metadata=AnalysisMetadata(
                provider="mock",
                model="mock",
                prompt_version="mock-v1",
                response_format="none",
                context_characters=analysis_request_characters(request),
            ),
        )

    @staticmethod
    def _summary(risk_count: int, inconclusive_count: int) -> str:
        if risk_count:
            return f"Analyse mock deterministe : {risk_count} risque(s) derive(s) des resultats M3."
        if inconclusive_count:
            return (
                "Analyse mock deterministe : aucun risque confirme, mais des informations "
                "manquent pour conclure sur certaines regles."
            )
        return "Analyse mock deterministe : aucun risque derive des resultats M3."

    @staticmethod
    def _assessment(
        problem_rules: tuple[AnalysisRuleContext, ...],
        inconclusive_rules: tuple[AnalysisRuleContext, ...],
    ) -> OverallAssessment:
        if not problem_rules:
            return (
                OverallAssessment.INSUFFICIENT_EVIDENCE
                if inconclusive_rules
                else OverallAssessment.SOUND
            )
        severities = {_SEVERITY_MAP[result.severity] for result in problem_rules}
        if RiskSeverity.CRITICAL in severities:
            return OverallAssessment.CRITICAL_RISKS
        if RiskSeverity.HIGH in severities:
            return OverallAssessment.SIGNIFICANT_RISKS
        return OverallAssessment.CONCERNS

    def _risk(self, index: int, result: AnalysisRuleContext) -> ArchitectureRisk:
        severity = _SEVERITY_MAP[result.severity]
        if result.status is EvaluationStatus.ERROR:
            severity = self._max_severity(severity, RiskSeverity.MEDIUM)
        return ArchitectureRisk(
            id=f"MOCK-RISK-{index:03d}",
            title=f"Risque lie a la regle {result.rule_id}",
            description=result.message,
            severity=severity,
            confidence=0.6 if result.status is EvaluationStatus.ERROR else 0.9,
            recommendation=result.recommendation,
            affected_element_ids=result.element_ids,
            affected_relationship_ids=result.relationship_ids,
            related_rule_ids=(result.rule_id,),
            evidence=(
                EvidenceReference(
                    source=AnalysisSource.M3_RULE_RESULT,
                    description=(
                        f"Regle {result.rule_id} evaluee avec le statut {result.status.value}."
                    ),
                    rule_id=result.rule_id,
                ),
            ),
        )

    def _recommendation(
        self,
        index: int,
        result: AnalysisRuleContext,
        risk: ArchitectureRisk,
    ) -> ArchitectureRecommendation:
        return ArchitectureRecommendation(
            id=f"MOCK-REC-{index:03d}",
            title=f"Corriger {result.rule_id}",
            description=result.recommendation,
            priority=risk.severity,
            related_risk_ids=(risk.id,),
            related_rule_ids=(result.rule_id,),
            affected_element_ids=result.element_ids,
            affected_relationship_ids=result.relationship_ids,
            evidence=risk.evidence,
        )

    @staticmethod
    def _max_severity(left: RiskSeverity, right: RiskSeverity) -> RiskSeverity:
        return left if _SEVERITY_RANK[left] >= _SEVERITY_RANK[right] else right
