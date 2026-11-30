"""Application-owned grounding of AI references against M3 and the C4 model."""

from __future__ import annotations

from dataclasses import replace

from architecture_guardian.domain.analysis import (
    AnalysisHypothesis,
    AnalysisObservation,
    AnalysisSource,
    AnalysisStatus,
    ArchitectureAnalysisReport,
    ArchitectureRecommendation,
    ArchitectureRisk,
    EvidenceReference,
    GroundingWarning,
    MissingInformation,
    OverallAssessment,
)
from architecture_guardian.domain.rules.enums import GateStatus, GlobalStatus
from architecture_guardian.domain.rules.report import EvaluationReport

_UNKNOWN_ELEMENT = "UNKNOWN_ELEMENT"
_UNKNOWN_RELATIONSHIP = "UNKNOWN_RELATIONSHIP"
_UNKNOWN_RULE = "UNKNOWN_RULE"
_UNKNOWN_RISK = "UNKNOWN_RISK"
_UNGROUNDED_RISK = "UNGROUNDED_RISK"
_UNGROUNDED_RECOMMENDATION = "UNGROUNDED_RECOMMENDATION"
_UNGROUNDED_OBSERVATION = "UNGROUNDED_OBSERVATION"
_ASSESSMENT_CONTRADICTS_M3 = "ASSESSMENT_CONTRADICTS_M3"


class _Warnings:
    def __init__(self) -> None:
        self._items: list[GroundingWarning] = []
        self._seen: set[tuple[str, str, str | None]] = set()

    def add(self, code: str, message: str, reference: str | None = None) -> None:
        key = (code, message, reference)
        if key in self._seen:
            return
        self._seen.add(key)
        self._items.append(GroundingWarning(code=code, message=message, reference=reference))

    def as_tuple(self) -> tuple[GroundingWarning, ...]:
        return tuple(self._items)


class AnalysisGroundingValidator:
    """Remove unknown references and compute grounding flags in the application.

    Unknown references never reject the whole analysis. They are removed, recorded
    as warnings, and the affected item is marked ``grounded=False`` when no valid
    reference remains. The ``grounded`` flag is never accepted from the provider.
    """

    def validate(
        self,
        report: ArchitectureAnalysisReport,
        evaluation: EvaluationReport,
    ) -> ArchitectureAnalysisReport:
        if report.status is not AnalysisStatus.COMPLETED:
            return report

        model = evaluation.workspace.model
        element_ids = {element.id for element in model.elements}
        relationship_ids = {relationship.id for relationship in model.relationships}
        rule_ids = {result.rule_id for result in evaluation.results}
        risk_ids = {risk.id for risk in report.risks}
        warnings = _Warnings()

        risks = tuple(
            self._ground_risk(risk, element_ids, relationship_ids, rule_ids, warnings)
            for risk in report.risks
        )
        recommendations = tuple(
            self._ground_recommendation(
                recommendation,
                element_ids,
                relationship_ids,
                rule_ids,
                risk_ids,
                warnings,
            )
            for recommendation in report.recommendations
        )
        observations = tuple(
            self._ground_observation(
                observation,
                element_ids,
                relationship_ids,
                rule_ids,
                warnings,
            )
            for observation in report.observations
        )
        hypotheses = tuple(
            self._ground_hypothesis(
                hypothesis,
                element_ids,
                relationship_ids,
                rule_ids,
                warnings,
            )
            for hypothesis in report.hypotheses
        )
        missing_information = tuple(
            self._ground_missing_information(
                item,
                element_ids,
                relationship_ids,
                rule_ids,
                warnings,
            )
            for item in report.missing_information
        )

        if (
            evaluation.quality_gate.status is GateStatus.FAIL
            or evaluation.global_status is GlobalStatus.FAIL
        ) and report.overall_assessment in {
            OverallAssessment.SOUND,
            OverallAssessment.CONCERNS,
        }:
            warnings.add(
                _ASSESSMENT_CONTRADICTS_M3,
                "The AI overall assessment is more favorable than the deterministic "
                "M3 evaluation; M3 remains authoritative.",
            )

        return replace(
            report,
            risks=risks,
            recommendations=recommendations,
            observations=observations,
            hypotheses=hypotheses,
            missing_information=missing_information,
            grounding_warnings=warnings.as_tuple(),
        )

    def _ground_risk(
        self,
        risk: ArchitectureRisk,
        element_ids: set[str],
        relationship_ids: set[str],
        rule_ids: set[str],
        warnings: _Warnings,
    ) -> ArchitectureRisk:
        affected_elements = self._filter_ids(
            risk.affected_element_ids,
            element_ids,
            _UNKNOWN_ELEMENT,
            "Risk references an unknown element",
            warnings,
        )
        affected_relationships = self._filter_ids(
            risk.affected_relationship_ids,
            relationship_ids,
            _UNKNOWN_RELATIONSHIP,
            "Risk references an unknown relationship",
            warnings,
        )
        related_rules = self._filter_ids(
            risk.related_rule_ids,
            rule_ids,
            _UNKNOWN_RULE,
            "Risk references an unknown M3 rule",
            warnings,
        )
        evidence = self._ground_evidence(
            risk.evidence,
            element_ids,
            relationship_ids,
            rule_ids,
            warnings,
        )
        grounded = bool(
            affected_elements
            or affected_relationships
            or related_rules
            or self._evidence_has_reference(evidence)
        )
        if not grounded:
            warnings.add(
                _UNGROUNDED_RISK,
                "Risk has no valid reference after grounding.",
                risk.id,
            )
        return replace(
            risk,
            affected_element_ids=affected_elements,
            affected_relationship_ids=affected_relationships,
            related_rule_ids=related_rules,
            evidence=evidence,
            grounded=grounded,
        )

    def _ground_recommendation(
        self,
        recommendation: ArchitectureRecommendation,
        element_ids: set[str],
        relationship_ids: set[str],
        rule_ids: set[str],
        risk_ids: set[str],
        warnings: _Warnings,
    ) -> ArchitectureRecommendation:
        related_risks = self._filter_ids(
            recommendation.related_risk_ids,
            risk_ids,
            _UNKNOWN_RISK,
            "Recommendation references an unknown risk",
            warnings,
        )
        related_rules = self._filter_ids(
            recommendation.related_rule_ids,
            rule_ids,
            _UNKNOWN_RULE,
            "Recommendation references an unknown M3 rule",
            warnings,
        )
        affected_elements = self._filter_ids(
            recommendation.affected_element_ids,
            element_ids,
            _UNKNOWN_ELEMENT,
            "Recommendation references an unknown element",
            warnings,
        )
        affected_relationships = self._filter_ids(
            recommendation.affected_relationship_ids,
            relationship_ids,
            _UNKNOWN_RELATIONSHIP,
            "Recommendation references an unknown relationship",
            warnings,
        )
        evidence = self._ground_evidence(
            recommendation.evidence,
            element_ids,
            relationship_ids,
            rule_ids,
            warnings,
        )
        grounded = bool(
            related_risks
            or related_rules
            or affected_elements
            or affected_relationships
            or self._evidence_has_reference(evidence)
        )
        if not grounded:
            warnings.add(
                _UNGROUNDED_RECOMMENDATION,
                "Recommendation has no valid reference after grounding.",
                recommendation.id,
            )
        return replace(
            recommendation,
            related_risk_ids=related_risks,
            related_rule_ids=related_rules,
            affected_element_ids=affected_elements,
            affected_relationship_ids=affected_relationships,
            evidence=evidence,
            grounded=grounded,
        )

    def _ground_observation(
        self,
        observation: AnalysisObservation,
        element_ids: set[str],
        relationship_ids: set[str],
        rule_ids: set[str],
        warnings: _Warnings,
    ) -> AnalysisObservation:
        elements = self._filter_ids(
            observation.element_ids,
            element_ids,
            _UNKNOWN_ELEMENT,
            "Observation references an unknown element",
            warnings,
        )
        relationships = self._filter_ids(
            observation.relationship_ids,
            relationship_ids,
            _UNKNOWN_RELATIONSHIP,
            "Observation references an unknown relationship",
            warnings,
        )
        rules = self._filter_ids(
            observation.rule_ids,
            rule_ids,
            _UNKNOWN_RULE,
            "Observation references an unknown M3 rule",
            warnings,
        )
        grounded = bool(elements or relationships or rules)
        if not grounded:
            warnings.add(
                _UNGROUNDED_OBSERVATION,
                "Observation has no valid reference after grounding.",
                observation.id,
            )
        return replace(
            observation,
            element_ids=elements,
            relationship_ids=relationships,
            rule_ids=rules,
            grounded=grounded,
        )

    def _ground_hypothesis(
        self,
        hypothesis: AnalysisHypothesis,
        element_ids: set[str],
        relationship_ids: set[str],
        rule_ids: set[str],
        warnings: _Warnings,
    ) -> AnalysisHypothesis:
        elements = self._filter_ids(
            hypothesis.element_ids,
            element_ids,
            _UNKNOWN_ELEMENT,
            "Hypothesis references an unknown element",
            warnings,
        )
        relationships = self._filter_ids(
            hypothesis.relationship_ids,
            relationship_ids,
            _UNKNOWN_RELATIONSHIP,
            "Hypothesis references an unknown relationship",
            warnings,
        )
        rules = self._filter_ids(
            hypothesis.rule_ids,
            rule_ids,
            _UNKNOWN_RULE,
            "Hypothesis references an unknown M3 rule",
            warnings,
        )
        return replace(
            hypothesis,
            element_ids=elements,
            relationship_ids=relationships,
            rule_ids=rules,
            grounded=bool(elements or relationships or rules),
        )

    def _ground_missing_information(
        self,
        item: MissingInformation,
        element_ids: set[str],
        relationship_ids: set[str],
        rule_ids: set[str],
        warnings: _Warnings,
    ) -> MissingInformation:
        return replace(
            item,
            element_ids=self._filter_ids(
                item.element_ids,
                element_ids,
                _UNKNOWN_ELEMENT,
                "Missing information references an unknown element",
                warnings,
            ),
            relationship_ids=self._filter_ids(
                item.relationship_ids,
                relationship_ids,
                _UNKNOWN_RELATIONSHIP,
                "Missing information references an unknown relationship",
                warnings,
            ),
            rule_ids=self._filter_ids(
                item.rule_ids,
                rule_ids,
                _UNKNOWN_RULE,
                "Missing information references an unknown M3 rule",
                warnings,
            ),
        )

    def _ground_evidence(
        self,
        evidence_items: tuple[EvidenceReference, ...],
        element_ids: set[str],
        relationship_ids: set[str],
        rule_ids: set[str],
        warnings: _Warnings,
    ) -> tuple[EvidenceReference, ...]:
        grounded: list[EvidenceReference] = []
        for evidence in evidence_items:
            element_id = evidence.element_id
            if element_id is not None and element_id not in element_ids:
                warnings.add(
                    _UNKNOWN_ELEMENT,
                    "Evidence references an unknown element.",
                    element_id,
                )
                element_id = None
            relationship_id = evidence.relationship_id
            if relationship_id is not None and relationship_id not in relationship_ids:
                warnings.add(
                    _UNKNOWN_RELATIONSHIP,
                    "Evidence references an unknown relationship.",
                    relationship_id,
                )
                relationship_id = None
            rule_id = evidence.rule_id
            if rule_id is not None and rule_id not in rule_ids:
                warnings.add(
                    _UNKNOWN_RULE,
                    "Evidence references an unknown M3 rule.",
                    rule_id,
                )
                rule_id = None

            if evidence.source is AnalysisSource.M3_RULE_RESULT and rule_id is None:
                continue
            if evidence.source is AnalysisSource.MODEL_OBSERVATION and not any(
                (element_id, relationship_id, rule_id)
            ):
                continue
            grounded.append(
                replace(
                    evidence,
                    element_id=element_id,
                    relationship_id=relationship_id,
                    rule_id=rule_id,
                )
            )
        return tuple(grounded)

    @staticmethod
    def _evidence_has_reference(evidence: tuple[EvidenceReference, ...]) -> bool:
        return any(
            item.element_id is not None
            or item.relationship_id is not None
            or item.rule_id is not None
            for item in evidence
        )

    @staticmethod
    def _filter_ids(
        values: tuple[str, ...],
        known: set[str],
        code: str,
        message: str,
        warnings: _Warnings,
    ) -> tuple[str, ...]:
        kept: list[str] = []
        for value in values:
            if value in known:
                kept.append(value)
            else:
                warnings.add(code, message, value)
        return tuple(kept)
