"""Serialize report documents and existing domain results to stable payloads."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from typing import Any

from architecture_guardian.application.dto import ApplicationInfo
from architecture_guardian.application.reporting.document import ReportDocument
from architecture_guardian.application.reporting.exceptions import ReportError
from architecture_guardian.domain.analysis import (
    AnalysisHypothesis,
    AnalysisMetadata,
    AnalysisObservation,
    ArchitectureAnalysisReport,
    ArchitectureRecommendation,
    ArchitectureRisk,
    EvidenceReference,
    MissingInformation,
)
from architecture_guardian.domain.diagnostics import Diagnostic
from architecture_guardian.domain.model import Element, Relationship, Workspace
from architecture_guardian.domain.rules.quality_gate import QualityGateResult
from architecture_guardian.domain.rules.report import EvaluationReport, EvaluationSummary
from architecture_guardian.domain.rules.results import Finding, RuleResult

SCHEMA_VERSION = "1.1"


def _iso8601(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _application_payload(application: ApplicationInfo) -> dict[str, str]:
    return {
        "name": application.name,
        "version": application.version,
        "environment": application.environment,
    }


def _element_payload(element: Element) -> dict[str, Any]:
    return {
        "id": element.id,
        "architecture_id": element.architecture_id,
        "type": element.type.value,
        "name": element.name,
        "description": element.description,
        "technology": element.technology,
        "parent_id": element.parent_id,
    }


def _relationship_payload(relationship: Relationship) -> dict[str, Any]:
    return {
        "id": relationship.id,
        "architecture_id": relationship.architecture_id,
        "source_id": relationship.source_id,
        "destination_id": relationship.destination_id,
        "description": relationship.description,
        "technology": relationship.technology,
    }


def _architecture_payload(workspace: Workspace, source_path: str) -> dict[str, Any]:
    model = workspace.model
    elements_by_type = Counter(element.type.value for element in model.elements)
    return {
        "id": workspace.id,
        "name": workspace.name,
        "description": workspace.description,
        "source_path": source_path,
        "counts": {
            "elements": len(model.elements),
            "relationships": len(model.relationships),
            "views": len(model.views),
        },
        "elements_by_type": dict(sorted(elements_by_type.items())),
        "views": [
            {
                "key": view.key,
                "name": view.name,
                "type": view.type.value,
                "environment": view.environment,
            }
            for view in sorted(model.views, key=lambda item: item.key)
        ],
        "elements": [
            _element_payload(element)
            for element in sorted(model.elements, key=lambda item: item.id)
        ],
        "relationships": [
            _relationship_payload(relationship)
            for relationship in sorted(model.relationships, key=lambda item: item.id)
        ],
    }


def _diagnostic_payload(diagnostic: Diagnostic) -> dict[str, str]:
    return {
        "code": diagnostic.code.value,
        "severity": diagnostic.severity.value,
        "message": diagnostic.message,
        "path": diagnostic.path,
    }


def _diagnostics_payload(diagnostics: tuple[Diagnostic, ...]) -> list[dict[str, str]]:
    return [_diagnostic_payload(diagnostic) for diagnostic in diagnostics]


def _finding_payload(finding: Finding) -> dict[str, Any]:
    return {
        "subject": finding.subject.value,
        "subject_id": finding.subject_id,
        "message": finding.message,
        "context": dict(finding.context),
    }


def _rule_result_payload(result: RuleResult) -> dict[str, Any]:
    return {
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
        "findings": [_finding_payload(finding) for finding in result.findings],
    }


def _summary_payload(summary: EvaluationSummary) -> dict[str, Any]:
    return {
        "rules_evaluated": summary.rules_evaluated,
        "passed": summary.passed,
        "failed": summary.failed,
        "inconclusive": summary.inconclusive,
        "not_applicable": summary.not_applicable,
        "errors": summary.errors,
        "violations_by_severity": {
            severity.value: count for severity, count in summary.violations_by_severity.items()
        },
    }


def _quality_gate_payload(quality_gate: QualityGateResult) -> dict[str, Any]:
    return {
        "status": quality_gate.status.value,
        "blocking_severities": sorted(
            severity.value for severity in quality_gate.blocking_severities
        ),
        "blocking_rule_ids": list(quality_gate.blocking_rule_ids),
        "fail_on_inconclusive": quality_gate.fail_on_inconclusive,
        "reason": quality_gate.reason,
    }


def deterministic_validation_payload(report: EvaluationReport) -> dict[str, Any]:
    """Serialize the M3 section without duplicating architecture metadata."""
    return {
        "global_status": report.global_status.value,
        "quality_gate": _quality_gate_payload(report.quality_gate),
        "summary": _summary_payload(report.summary),
        "results": [_rule_result_payload(result) for result in report.results],
        "disabled_rule_ids": list(report.disabled_rule_ids),
    }


def evaluation_report_payload(report: EvaluationReport) -> dict[str, Any]:
    """Serialize the deterministic M3 report without changing it."""
    return {
        "workspace": {
            "id": report.workspace.id,
            "name": report.workspace.name,
            "description": report.workspace.description,
        },
        "structurizr_version": report.structurizr_version,
        "global_status": report.global_status.value,
        "disabled_rule_ids": list(report.disabled_rule_ids),
        "summary": _summary_payload(report.summary),
        "quality_gate": _quality_gate_payload(report.quality_gate),
        "mapping_diagnostics": _diagnostics_payload(report.diagnostics),
        "results": [_rule_result_payload(result) for result in report.results],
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


def _analysis_metadata_payload(metadata: AnalysisMetadata) -> dict[str, Any]:
    return {
        "provider": metadata.provider,
        "model": metadata.model,
        "prompt_version": metadata.prompt_version,
        "response_format": metadata.response_format,
        "duration_ms": metadata.duration_ms,
        "input_tokens": metadata.input_tokens,
        "output_tokens": metadata.output_tokens,
        "total_tokens": metadata.total_tokens,
        "reasoning_tokens": metadata.reasoning_tokens,
        "finish_reason": metadata.finish_reason,
        "content_characters": metadata.content_characters,
        "reasoning_characters": metadata.reasoning_characters,
        "max_output_tokens": metadata.max_output_tokens,
        "context_characters": metadata.context_characters,
        "context_truncated": metadata.context_truncated,
        "omitted_elements": metadata.omitted_elements,
        "omitted_relationships": metadata.omitted_relationships,
        "omitted_rules": metadata.omitted_rules,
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
        "metadata": _analysis_metadata_payload(report.metadata),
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


def report_payload(document: ReportDocument) -> dict[str, Any]:
    """Serialize a report document to the public, schema-versioned JSON contract."""
    evaluation = document.evaluation
    loaded = document.loaded

    if loaded is not None:
        workspace = loaded.workspace
        diagnostics = loaded.diagnostics
        structurizr_version = loaded.structurizr_version
    elif evaluation is not None:
        workspace = evaluation.workspace
        diagnostics = evaluation.diagnostics
        structurizr_version = evaluation.structurizr_version
    else:  # pragma: no cover - ReportDocument validates this invariant
        raise ReportError("A report document must contain loaded or evaluated results.")

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": _iso8601(document.generated_at),
        "application": _application_payload(document.application),
        "analysis_type": document.kind.value,
        "architecture": _architecture_payload(workspace, document.source_path),
        "structurizr_version": structurizr_version,
        "mapping_diagnostics": _diagnostics_payload(diagnostics),
        "deterministic_validation": (
            deterministic_validation_payload(evaluation) if evaluation is not None else None
        ),
        "ai_analysis": (
            analysis_report_payload(document.analysis) if document.analysis is not None else None
        ),
    }
