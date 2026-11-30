"""Tests for safe, bounded analysis context construction."""

from __future__ import annotations

from dataclasses import replace

import pytest

from architecture_guardian.application.exceptions import ArchitectureAnalysisError
from architecture_guardian.application.services import AnalysisContextBuilder, AnalysisContextLimits
from architecture_guardian.application.services.analysis_payload import analysis_request_json
from architecture_guardian.domain.analysis import AnalysisErrorCode
from architecture_guardian.domain.model import ArchitectureModel
from architecture_guardian.domain.rules.relationship_origin import RelationshipOrigin
from architecture_guardian.domain.rules.report import EvaluationSummary, compute_global_status
from tests.unit.analysis.helpers import analysis_model, evaluation_report


def test_context_redacts_sensitive_properties_and_text() -> None:
    report = evaluation_report()
    api = report.workspace.model.element("api")
    sensitive = replace(
        api,
        description="password=hunter2 and token: abc123 and OPENCODE_API_KEY=opencode-secret",
    )
    model = ArchitectureModel(
        elements=tuple(
            sensitive if element.id == "api" else element
            for element in report.workspace.model.elements
        ),
        relationships=report.workspace.model.relationships,
        views=report.workspace.model.views,
    )
    report = replace(report, workspace=replace(report.workspace, model=model))

    request = AnalysisContextBuilder().build(report)

    element = next(item for item in request.elements if item.id == "api")
    assert element.properties["password"] == "[REDACTED]"
    assert element.properties["connection_string"] == "[REDACTED]"
    assert element.properties["owner"] == "team-a"
    assert "hunter2" not in element.description
    assert "abc123" not in element.description
    assert "opencode-secret" not in element.description
    assert any("redacted" in warning for warning in request.warnings)
    assert request.context_truncated is True
    serialized = analysis_request_json(request)
    assert "do-not-send" not in serialized
    assert "postgresql://user:secret@db/app" not in serialized


def test_context_labels_implied_relationships_and_rule_scope() -> None:
    request = AnalysisContextBuilder().build(evaluation_report())

    explicit = next(item for item in request.relationships if item.id == "rel-api-db")
    implied = next(item for item in request.relationships if item.id == "rel-user-api")
    assert explicit.origin is RelationshipOrigin.EXPLICIT
    assert explicit.evaluated_by_default_rules is True
    assert implied.origin is RelationshipOrigin.IMPLIED
    assert implied.evaluated_by_default_rules is False


def test_context_truncates_descriptions_and_properties() -> None:
    limits = AnalysisContextLimits(
        max_description_chars=15,
        max_property_value_chars=5,
        max_properties_per_element=2,
    )

    request = AnalysisContextBuilder(limits).build(evaluation_report())

    api = next(item for item in request.elements if item.id == "api")
    assert api.description.endswith("[truncated]")
    assert api.description_truncated is True
    assert len(api.properties) == 2
    assert api.properties_omitted == 2
    assert any("truncated" in warning for warning in request.warnings)
    assert any("omitted" in warning for warning in request.warnings)
    assert request.context_truncated is True


def test_context_omits_descriptions_and_properties_by_configuration() -> None:
    limits = AnalysisContextLimits(
        include_descriptions=False,
        include_properties=False,
    )

    request = AnalysisContextBuilder(limits).build(evaluation_report())

    api = next(item for item in request.elements if item.id == "api")
    assert api.description == ""
    assert api.properties == {}
    assert api.properties_omitted == 4
    assert any("descriptions were omitted" in warning for warning in request.warnings)
    assert any("properties were omitted" in warning for warning in request.warnings)
    assert request.context_truncated is True


def test_context_reduces_detail_when_full_context_is_too_large() -> None:
    report = evaluation_report()
    full = AnalysisContextBuilder().build(report)
    limits = AnalysisContextLimits(max_input_chars=full.context_characters - 1)

    reduced = AnalysisContextBuilder(limits).build(report)

    assert reduced.context_characters <= limits.max_input_chars
    assert reduced.context_truncated is True
    assert any("maximum context size" in warning for warning in reduced.warnings)


def test_context_refuses_when_minimal_context_is_too_large() -> None:
    limits = AnalysisContextLimits(max_input_chars=1)

    with pytest.raises(ArchitectureAnalysisError) as error:
        AnalysisContextBuilder(limits).build(evaluation_report())

    assert error.value.code is AnalysisErrorCode.AI_CONTEXT_TOO_LARGE


def test_context_refuses_empty_workspace() -> None:
    report = evaluation_report()
    empty_model = ArchitectureModel(elements=(), relationships=(), views=())
    empty_report = replace(
        report,
        workspace=replace(report.workspace, model=empty_model),
        results=(),
        summary=EvaluationSummary.from_results(()),
        global_status=compute_global_status(()),
    )

    with pytest.raises(ArchitectureAnalysisError) as error:
        AnalysisContextBuilder().build(empty_report)

    assert error.value.code is AnalysisErrorCode.AI_INSUFFICIENT_CONTEXT


def test_context_characters_measure_exact_serialized_context() -> None:
    request = AnalysisContextBuilder().build(evaluation_report())

    assert request.context_characters == len(analysis_request_json(request))
    assert request.context_characters > 0


def test_context_has_deterministic_serialization() -> None:
    report = evaluation_report()
    builder = AnalysisContextBuilder()

    first = analysis_request_json(builder.build(report))
    second = analysis_request_json(builder.build(report))

    assert first == second
    assert analysis_model().elements[0].id in first
