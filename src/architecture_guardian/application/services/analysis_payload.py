"""Canonical JSON representation of the bounded analysis context."""

from __future__ import annotations

import json

from architecture_guardian.domain.analysis import (
    AnalysisElementContext,
    AnalysisRelationshipContext,
    AnalysisRuleContext,
    ArchitectureAnalysisRequest,
)


def _element_payload(element: AnalysisElementContext) -> dict[str, object]:
    return {
        "id": element.id,
        "name": element.name,
        "type": element.type.value,
        "description": element.description,
        "technology": element.technology,
        "tags": list(element.tags),
        "properties": dict(element.properties),
        "parent_id": element.parent_id,
        "architecture_id": element.architecture_id,
        "instance_of_id": element.instance_of_id,
        "environment": element.environment,
        "description_truncated": element.description_truncated,
        "properties_omitted": element.properties_omitted,
    }


def _relationship_payload(relationship: AnalysisRelationshipContext) -> dict[str, object]:
    return {
        "id": relationship.id,
        "source_id": relationship.source_id,
        "destination_id": relationship.destination_id,
        "description": relationship.description,
        "technology": relationship.technology,
        "tags": list(relationship.tags),
        "properties": dict(relationship.properties),
        "origin": relationship.origin.value,
        "evaluated_by_default_rules": relationship.evaluated_by_default_rules,
        "architecture_id": relationship.architecture_id,
        "description_truncated": relationship.description_truncated,
        "properties_omitted": relationship.properties_omitted,
    }


def _rule_payload(result: AnalysisRuleContext) -> dict[str, object]:
    return {
        "rule_id": result.rule_id,
        "rule_name": result.rule_name,
        "rule_version": result.rule_version,
        "status": result.status.value,
        "severity": result.severity.value,
        "message": result.message,
        "recommendation": result.recommendation,
        "element_ids": list(result.element_ids),
        "relationship_ids": list(result.relationship_ids),
        "findings": [
            {
                "subject": finding.subject.value,
                "subject_id": finding.subject_id,
                "message": finding.message,
            }
            for finding in result.findings
        ],
    }


def analysis_request_payload(request: ArchitectureAnalysisRequest) -> dict[str, object]:
    """Return the exact payload exposed to the model, without prompts or secrets."""
    return {
        "workspace": {
            "id": request.workspace_id,
            "name": request.workspace_name,
            "description": request.workspace_description,
        },
        "elements": [_element_payload(element) for element in request.elements],
        "relationships": [
            _relationship_payload(relationship) for relationship in request.relationships
        ],
        "m3_rule_results": [_rule_payload(result) for result in request.rule_results],
        "context": {
            "truncated": request.context_truncated,
            "omitted_element_ids": list(request.omitted_element_ids),
            "omitted_relationship_ids": list(request.omitted_relationship_ids),
            "omitted_rule_ids": list(request.omitted_rule_ids),
            "warnings": list(request.warnings),
        },
    }


def analysis_request_json(
    request: ArchitectureAnalysisRequest,
    *,
    indent: int | None = 2,
) -> str:
    """Serialize the context deterministically for prompt construction."""
    return json.dumps(
        analysis_request_payload(request),
        ensure_ascii=False,
        sort_keys=True,
        indent=indent,
    )


def analysis_request_characters(request: ArchitectureAnalysisRequest) -> int:
    """Count the exact architecture-context characters included in the prompt.

    The measured value is the length of the JSON block produced by
    :func:`analysis_request_json` and inserted verbatim into the user prompt.
    It excludes the system prompt, user instructions, nonce delimiters, HTTP
    headers and the model response.
    """
    return len(analysis_request_json(request))
