"""Tests for dataset schemas and result serialization."""

from __future__ import annotations

import pytest

from architecture_guardian.evaluation.models import (
    CaseResult,
    CaseStatus,
    DatasetCaseError,
    parse_dataset_case,
)
from tests.unit.evaluation.helpers import make_case, make_result, wrapped_case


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


def test_case_result_round_trips() -> None:
    result = make_result()

    restored = CaseResult.from_payload(result.to_payload())

    assert restored.case_id == result.case_id
    assert restored.status is CaseStatus.COMPLETED
    assert restored.analysis is not None
    assert restored.analysis.risks[0].title == "Accès direct à la base de données"
