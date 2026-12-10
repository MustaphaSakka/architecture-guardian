"""Tests for dataset schemas and result serialization."""

from __future__ import annotations

import pytest

from architecture_guardian.evaluation.models import (
    CaseAnalysis,
    CaseResult,
    CaseStatus,
    DatasetCaseError,
    parse_dataset_case,
)
from architecture_guardian.infrastructure.reporting.serialization import (
    analysis_report_payload,
)
from architecture_guardian.interfaces.mcp.schemas import AnalysisReportOutput
from tests.unit.evaluation.helpers import (
    make_case,
    make_provider_failure_report,
    make_result,
    wrapped_case,
)


def test_parse_dataset_case_accepts_double_wrapping() -> None:
    case = make_case()
    raw_input, raw_expected, raw_metadata = wrapped_case(case)

    parsed = parse_dataset_case(
        item_id=case.item_id,
        raw_input=raw_input,
        raw_expected=raw_expected,
        raw_metadata=raw_metadata,
    )

    assert parsed.payload.case_id == "M4-001"
    assert parsed.expected.expected_risk_count == 1
    assert parsed.metadata.category == "direct_database_access"


def test_parse_dataset_case_accepts_unwrapped_values() -> None:
    case = make_case()

    parsed = parse_dataset_case(
        item_id=case.item_id,
        raw_input=case.payload.model_dump(),
        raw_expected=case.expected.model_dump(),
        raw_metadata=case.metadata.model_dump(),
    )

    assert parsed.payload.case_id == "M4-001"


def test_invalid_dataset_item_raises_typed_error() -> None:
    with pytest.raises(DatasetCaseError) as error:
        parse_dataset_case(
            item_id="bad",
            raw_input={"unexpected": True},
            raw_expected={"expected_output": {}},
            raw_metadata={"metadata": {}},
        )

    assert error.value.code == "DATASET_INVALID_ITEM"


def test_provider_failure_preserves_diagnostic_fields() -> None:
    analysis = CaseAnalysis.from_report(make_provider_failure_report())

    assert analysis.error_code == "AI_INVALID_RESPONSE"
    assert analysis.error_type == "AI_INVALID_RESPONSE"
    assert analysis.validation_stage == "domain"
    assert analysis.invalid_fields == ("evidence.rule_id",)
    assert analysis.diagnostic_code == "DOMAIN_EVIDENCE_M3_RULE_ID_REQUIRED"
    assert analysis.finish_reason == "stop"
    assert analysis.content_characters == 12_345
    assert analysis.max_output_tokens == 16_000


def test_diagnostic_trailer_keeps_rest_and_mcp_contracts_compatible() -> None:
    report = make_provider_failure_report()

    payload = analysis_report_payload(report)
    output = AnalysisReportOutput.from_domain(report)

    assert payload["error_code"] == "AI_INVALID_RESPONSE"
    assert "diagnostic=" in str(payload["error_message"])
    assert output.error_code is not None
    assert output.error_code.value == "AI_INVALID_RESPONSE"
    assert output.error_message is not None
    assert "diagnostic=" in output.error_message


def test_case_result_round_trips() -> None:
    result = make_result()

    restored = CaseResult.from_payload(result.to_payload())

    assert restored.case_id == result.case_id
    assert restored.status is CaseStatus.COMPLETED
    assert restored.analysis is not None
    assert restored.analysis.risks[0].title == "Accès direct à la base de données"
