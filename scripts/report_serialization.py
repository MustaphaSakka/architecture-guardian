"""Presentation-only serialization shared by the demonstration scripts."""

from __future__ import annotations

from typing import Any

from architecture_guardian.domain.analysis import (
    AnalysisHypothesis,
    AnalysisObservation,
    ArchitectureAnalysisReport,
    ArchitectureRecommendation,
    ArchitectureRisk,
    EvidenceReference,
    MissingInformation,
)
from architecture_guardian.domain.rules.report import EvaluationReport


def evaluation_report_payload(report: EvaluationReport) -> dict[str, Any]:
    """Serialize the deterministic M3 report without changing it."""
    summary = report.summary
    quality_gate = report.quality_gate
    return {
        "workspace": {
            "id": report.workspace.id,
            "name": report.workspace.name,
            "description": report.workspace.description,
        },
        "structurizr_version": report.structurizr_version,
        "global_status": report.global_status.value,
        "disabled_rule_ids": list(report.disabled_rule_ids),
        "summary": {
            "rules_evaluated": summary.rules_evaluated,
            "passed": summary.passed,
            "failed": summary.failed,
            "inconclusive": summary.inconclusive,
            "not_applicable": summary.not_applicable,
            "errors": summary.errors,
            "violations_by_severity": {
                severity.value: count for severity, count in summary.violations_by_severity.items()
            },
        },
        "quality_gate": {
            "status": quality_gate.status.value,
            "blocking_severities": sorted(
                severity.value for severity in quality_gate.blocking_severities
            ),
            "blocking_rule_ids": list(quality_gate.blocking_rule_ids),
            "fail_on_inconclusive": quality_gate.fail_on_inconclusive,
            "reason": quality_gate.reason,
        },
        "mapping_diagnostics": [
            {
                "code": diagnostic.code.value,
                "severity": diagnostic.severity.value,
                "message": diagnostic.message,
                "path": diagnostic.path,
            }
            for diagnostic in report.diagnostics
        ],
        "results": [
            {
                "rule_id": result.rule_id,
                "rule_name": result.rule_name,
                "rule_version": result.rule_version,
                "status": result.status.value,
                "severity": result.severity.value,
                "message": result.message,
                "description": result.description,
                "recommendation": result.recommendation,
                "element_ids": list(result.element_ids),
                "relationship_ids": list(result.relationship_ids),
                "context": dict(result.context),
                "findings": [
                    {
                        "subject": finding.subject.value,
                        "subject_id": finding.subject_id,
                        "message": finding.message,
                        "context": dict(finding.context),
                    }
                    for finding in result.findings
                ],
            }
            for result in report.results
        ],
    }


def _evidence_payload(evidence: EvidenceReference) -> dict[str, Any]:
    return {
        "source": evidence.source.value,
        "description": evidence.description,
        "element_id": evidence.element_id,
        "relationship_id": evidence.relationship_id,
        "rule_id": evidence.rule_id,
    }


def _risk_payload(risk: ArchitectureRisk) -> dict[str, Any]:
    return {
        "id": risk.id,
        "title": risk.title,
        "description": risk.description,
        "severity": risk.severity.value,
        "confidence": risk.confidence,
        "recommendation": risk.recommendation,
        "affected_element_ids": list(risk.affected_element_ids),
        "affected_relationship_ids": list(risk.affected_relationship_ids),
        "related_rule_ids": list(risk.related_rule_ids),
        "evidence": [_evidence_payload(item) for item in risk.evidence],
        "grounded": risk.grounded,
    }


def _recommendation_payload(
    recommendation: ArchitectureRecommendation,
) -> dict[str, Any]:
    return {
        "id": recommendation.id,
        "title": recommendation.title,
        "description": recommendation.description,
        "priority": recommendation.priority.value,
        "related_risk_ids": list(recommendation.related_risk_ids),
        "related_rule_ids": list(recommendation.related_rule_ids),
        "affected_element_ids": list(recommendation.affected_element_ids),
        "affected_relationship_ids": list(recommendation.affected_relationship_ids),
        "evidence": [_evidence_payload(item) for item in recommendation.evidence],
        "grounded": recommendation.grounded,
    }


def _observation_payload(observation: AnalysisObservation) -> dict[str, Any]:
    return {
        "id": observation.id,
        "text": observation.text,
        "source": observation.source.value,
        "element_ids": list(observation.element_ids),
        "relationship_ids": list(observation.relationship_ids),
        "rule_ids": list(observation.rule_ids),
        "grounded": observation.grounded,
    }


def _hypothesis_payload(hypothesis: AnalysisHypothesis) -> dict[str, Any]:
    return {
        "id": hypothesis.id,
        "text": hypothesis.text,
        "rationale": hypothesis.rationale,
        "element_ids": list(hypothesis.element_ids),
        "relationship_ids": list(hypothesis.relationship_ids),
        "rule_ids": list(hypothesis.rule_ids),
        "grounded": hypothesis.grounded,
    }


def _missing_information_payload(item: MissingInformation) -> dict[str, Any]:
    return {
        "id": item.id,
        "description": item.description,
        "impact": item.impact,
        "element_ids": list(item.element_ids),
        "relationship_ids": list(item.relationship_ids),
        "rule_ids": list(item.rule_ids),
    }


def analysis_report_payload(report: ArchitectureAnalysisReport) -> dict[str, Any]:
    """Serialize the separate M4 report, including grounding and provenance."""
    return {
        "status": report.status.value,
        "summary": report.summary,
        "overall_assessment": (
            report.overall_assessment.value if report.overall_assessment is not None else None
        ),
        "error_code": report.error_code.value if report.error_code is not None else None,
        "error_message": report.error_message,
        "metadata": {
            "provider": report.metadata.provider,
            "model": report.metadata.model,
            "prompt_version": report.metadata.prompt_version,
            "response_format": report.metadata.response_format,
            "duration_ms": report.metadata.duration_ms,
            "input_tokens": report.metadata.input_tokens,
            "output_tokens": report.metadata.output_tokens,
            "total_tokens": report.metadata.total_tokens,
            "reasoning_tokens": report.metadata.reasoning_tokens,
            "finish_reason": report.metadata.finish_reason,
            "content_characters": report.metadata.content_characters,
            "reasoning_characters": report.metadata.reasoning_characters,
            "max_output_tokens": report.metadata.max_output_tokens,
            "context_characters": report.metadata.context_characters,
            "context_truncated": report.metadata.context_truncated,
            "omitted_elements": report.metadata.omitted_elements,
            "omitted_relationships": report.metadata.omitted_relationships,
            "omitted_rules": report.metadata.omitted_rules,
        },
        "context_warnings": list(report.context_warnings),
        "grounding_warnings": [
            {
                "code": warning.code,
                "message": warning.message,
                "reference": warning.reference,
            }
            for warning in report.grounding_warnings
        ],
        "risks": [_risk_payload(risk) for risk in report.risks],
        "recommendations": [
            _recommendation_payload(recommendation) for recommendation in report.recommendations
        ],
        "observations": [_observation_payload(observation) for observation in report.observations],
        "hypotheses": [_hypothesis_payload(hypothesis) for hypothesis in report.hypotheses],
        "missing_information": [
            _missing_information_payload(item) for item in report.missing_information
        ],
    }
