"""Tests for the evaluation runner and dry-run CLI."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import cast

import pytest

from architecture_guardian.application.use_cases import AnalyzeArchitecture
from architecture_guardian.evaluation import runner as runner_module
from architecture_guardian.evaluation.models import (
    CaseStatus,
    SyntheticElement,
    SyntheticRelationship,
)
from architecture_guardian.evaluation.runner import (
    EvaluationRunner,
    UnknownCaseIdError,
    dry_run_cases,
    main,
    prepare_cases,
)
from architecture_guardian.infrastructure.config import Settings
from tests.unit.evaluation.helpers import (
    FakeAnalyze,
    FakeDataset,
    FakeDatasetItem,
    FakeJudge,
    make_case,
    make_provider_failure_report,
    make_report,
    make_result,
    run_async,
    wrapped_case,
)


def _settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "ai_model": "fake-model",
        "ai_prompt_version": "m4-v1",
        "eval_max_concurrency": 1,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)  # type: ignore[arg-type]


def _runner(*, judge: FakeJudge | None = None) -> EvaluationRunner:
    return EvaluationRunner(
        settings=_settings(),
        analyze=cast(AnalyzeArchitecture, FakeAnalyze()),
        judge=judge,
    )


def _item(case_id: str = "M4-001") -> FakeDatasetItem:
    case = make_case(case_id=case_id)
    raw_input, raw_expected, raw_metadata = wrapped_case(case)
    return FakeDatasetItem(
        item_id=case.item_id,
        input=raw_input,
        expected_output=raw_expected,
        metadata=raw_metadata,
    )


def test_prepare_cases_filters_selected_case_ids() -> None:
    dataset = FakeDataset([_item("M4-001"), _item("M4-003")])

    prepared = prepare_cases(dataset, case_ids=frozenset({"M4-001"}))

    assert len(prepared) == 1
    assert prepared[0].case is not None
    assert prepared[0].case.payload.case_id == "M4-001"


def test_selected_invalid_case_remains_invalid_without_execution() -> None:
    case = make_case(
        case_id="M4-004",
        elements=[SyntheticElement(id="core", name="Core", type="Container")],
        relationships=[
            SyntheticRelationship(source="core", destination="missing", description="Gère")
        ],
    )
    raw_input, raw_expected, raw_metadata = wrapped_case(case)
    item = FakeDatasetItem(
        item_id=case.item_id,
        input=raw_input,
        expected_output=raw_expected,
        metadata=raw_metadata,
    )
    fake_analyze = FakeAnalyze()
    runner = EvaluationRunner(
        settings=_settings(),
        analyze=cast(AnalyzeArchitecture, fake_analyze),
    )
    prepared = prepare_cases(
        FakeDataset([item]),
        case_ids=frozenset({"M4-004"}),
    )

    assert len(prepared) == 1
    assert prepared[0].valid is False
    run_result = run_async(runner._run_item(prepared[0].item))

    assert run_result.status is CaseStatus.DATASET_INVALID
    assert fake_analyze.evaluations == []


def test_unknown_case_id_is_rejected() -> None:
    dataset = FakeDataset([_item("M4-001")])

    with pytest.raises(UnknownCaseIdError, match="M4-999"):
        prepare_cases(dataset, case_ids=frozenset({"M4-999"}))


def test_runner_passes_selected_items_to_experiment() -> None:
    dataset = FakeDataset([_item("M4-001"), _item("M4-003")])
    prepared = prepare_cases(dataset, case_ids=frozenset({"M4-001"}))
    runner = _runner()

    runner.run(dataset, items=[prepared[0].item])

    assert dataset.run_items == [prepared[0].item]


def test_prepare_cases_separates_valid_and_invalid_cases() -> None:
    valid = _item("M4-001")
    invalid_case = make_case(
        case_id="M4-004",
        elements=[SyntheticElement(id="core", name="Core", type="Container")],
        relationships=[
            SyntheticRelationship(source="core", destination="missing", description="Gère")
        ],
    )
    raw_input, raw_expected, raw_metadata = wrapped_case(invalid_case)
    invalid = FakeDatasetItem(
        item_id=invalid_case.item_id,
        input=raw_input,
        expected_output=raw_expected,
        metadata=raw_metadata,
    )
    inactive = FakeDatasetItem(
        item_id="inactive",
        input=valid.input,
        expected_output=valid.expected_output,
        metadata=valid.metadata,
        status="INACTIVE",
    )

    prepared = prepare_cases(FakeDataset([valid, invalid, inactive]))
    dry = dry_run_cases(prepared)

    assert len(prepared) == 2
    assert [case.status for case in dry] == ["VALID", "INVALID"]
    assert dry[1].errors


async def test_run_item_completes_without_expected_data_in_output() -> None:
    result = await _runner()._run_item(_item())

    payload = result.to_payload()
    assert result.status is CaseStatus.COMPLETED
    assert payload["status"] == "COMPLETED"
    assert "expected_output" not in payload
    assert "scenario" not in payload
    assert "description" not in payload
    assert payload["analysis"] is not None


async def test_run_item_invalid_dataset_case() -> None:
    case = make_case(
        elements=[SyntheticElement(id="core", name="Core", type="Container")],
        relationships=[
            SyntheticRelationship(source="core", destination="missing", description="Gère")
        ],
    )
    raw_input, raw_expected, raw_metadata = wrapped_case(case)
    item = FakeDatasetItem(
        item_id=case.item_id,
        input=raw_input,
        expected_output=raw_expected,
        metadata=raw_metadata,
    )
    fake_analyze = FakeAnalyze()
    runner = EvaluationRunner(
        settings=_settings(),
        analyze=cast(AnalyzeArchitecture, fake_analyze),
    )

    result = await runner._run_item(item)

    assert result.status is CaseStatus.DATASET_INVALID
    assert result.error_code is not None
    assert result.dataset_errors
    assert fake_analyze.evaluations == []


async def test_run_item_records_analysis_failure() -> None:
    runner = EvaluationRunner(
        settings=_settings(),
        analyze=cast(AnalyzeArchitecture, FakeAnalyze()),
    )
    runner._analyze.error = RuntimeError("boom")  # type: ignore[attr-defined]

    result = await runner._run_item(_item())

    assert result.status is CaseStatus.FAILED
    assert result.error_code == "UNEXPECTED_ERROR"


async def test_run_item_propagates_provider_diagnostic_fields() -> None:
    runner = EvaluationRunner(
        settings=_settings(),
        analyze=cast(
            AnalyzeArchitecture,
            FakeAnalyze(report=make_provider_failure_report()),
        ),
    )

    result = await runner._run_item(_item())

    assert result.status is CaseStatus.FAILED
    assert result.error_type == "AI_INVALID_RESPONSE"
    assert result.validation_stage == "domain"
    assert result.invalid_fields == ("evidence.rule_id",)
    assert result.diagnostic_code == "DOMAIN_EVIDENCE_M3_RULE_ID_REQUIRED"
    assert result.finish_reason == "stop"
    assert result.content_characters == 12_345
    assert result.max_output_tokens == 16_000


async def test_evaluator_adds_recommendation_quality_only_with_judge() -> None:
    case = make_case()
    result = make_result(report=make_report())
    raw_input, raw_expected, raw_metadata = wrapped_case(case)

    without_judge = await _runner()._evaluator(
        input=raw_input,
        output=result.to_payload(),
        expected_output=raw_expected,
        metadata=raw_metadata,
    )
    with_judge = await _runner(judge=FakeJudge(score=4.0))._evaluator(
        input=raw_input,
        output=result.to_payload(),
        expected_output=raw_expected,
        metadata=raw_metadata,
    )

    assert "recommendation_quality" not in {evaluation.name for evaluation in without_judge}
    assert {evaluation.name: evaluation.value for evaluation in with_judge}[
        "recommendation_quality"
    ] == 4.0


async def test_evaluator_handles_invalid_output_without_raising() -> None:
    case = make_case()
    raw_input, raw_expected, raw_metadata = wrapped_case(case)

    evaluations = await _runner()._evaluator(
        input=raw_input,
        output={"status": "DATASET_INVALID"},
        expected_output=raw_expected,
        metadata=raw_metadata,
    )

    assert evaluations[0].name == "case_completed"
    assert evaluations[0].value == 0.0


def test_run_forwards_experiment_metadata() -> None:
    dataset = FakeDataset([_item()])
    runner = _runner()

    runner.run(dataset)

    kwargs = dataset.run_kwargs
    assert kwargs["name"] == "architecture-guardian-m4-evaluation"
    assert "fake-model" in str(kwargs["run_name"])
    assert kwargs["max_concurrency"] == 1
    metadata = kwargs["metadata"]
    assert isinstance(metadata, dict)
    assert metadata["dataset"] == dataset.name
    assert metadata["model"] == "fake-model"
    assert metadata["judge_model"] == "none"


def test_run_evaluator_aggregates_completed_and_failed_cases() -> None:
    case = make_case()
    completed = make_result(report=make_report())
    raw_input, raw_expected, raw_metadata = wrapped_case(case)
    item = SimpleNamespace(
        input=raw_input,
        expected_output=raw_expected,
        metadata=raw_metadata,
    )
    item_results = [
        SimpleNamespace(
            item=item,
            output=completed.to_payload(),
            evaluations=[
                SimpleNamespace(
                    name="recommendation_quality",
                    value=4.0,
                    metadata={"scored_count": 1},
                )
            ],
        ),
        SimpleNamespace(
            item=item,
            output=make_result(status=CaseStatus.FAILED).to_payload(),
            evaluations=[],
        ),
    ]

    evaluations = _runner()._run_evaluator(item_results=item_results)
    values = {evaluation.name: evaluation.value for evaluation in evaluations}

    assert values["completion_rate"] == 0.5
    assert values["failed_cases"] == 1.0
    assert values["risk_detection_rate"] == 1.0
    assert values["recommendation_quality"] == 4.0


def test_dry_run_cli_makes_no_ai_call(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    dataset = FakeDataset([_item()])
    reader = SimpleNamespace(get_dataset=lambda name: dataset)
    client = SimpleNamespace(shutdown=lambda: None)
    settings = Settings(
        _env_file=None,
        langfuse_enabled=True,
        langfuse_public_key="pk-lf-test",
        langfuse_secret_key="sk-lf-test",
        ai_enabled=False,
    )
    monkeypatch.setattr(runner_module, "Settings", lambda: settings)
    monkeypatch.setattr(runner_module, "create_langfuse_client", lambda value: client)
    monkeypatch.setattr(runner_module, "LangfuseDatasetReader", lambda value: reader)

    assert main([]) == 0
    output = capsys.readouterr().out
    assert "Valid cases: 1" in output
    assert "Dry-run: no AI call and no experiment created." in output


def test_dry_run_cli_writes_json_for_selected_cases(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    dataset = FakeDataset([_item("M4-001"), _item("M4-003")])
    reader = SimpleNamespace(get_dataset=lambda name: dataset)
    client = SimpleNamespace(shutdown=lambda: None)
    settings = Settings(
        _env_file=None,
        langfuse_enabled=True,
        langfuse_public_key="pk-lf-test",
        langfuse_secret_key="sk-lf-test",
        ai_enabled=False,
    )
    monkeypatch.setattr(runner_module, "Settings", lambda: settings)
    monkeypatch.setattr(runner_module, "create_langfuse_client", lambda value: client)
    monkeypatch.setattr(runner_module, "LangfuseDatasetReader", lambda value: reader)
    destination = tmp_path / "reports" / "dry-run.json"

    assert main(["--case-ids", "M4-001", "--json-output", str(destination)]) == 0

    payload = json.loads(destination.read_text(encoding="utf-8"))
    assert payload["mode"] == "dry_run"
    assert payload["counts"]["total"] == 1
    assert payload["cases"][0]["case_id"] == "M4-001"
    assert "Dry-run" in capsys.readouterr().out


def test_unknown_case_id_is_rejected_by_cli(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    dataset = FakeDataset([_item("M4-001")])
    reader = SimpleNamespace(get_dataset=lambda name: dataset)
    client = SimpleNamespace(shutdown=lambda: None)
    settings = Settings(
        _env_file=None,
        langfuse_enabled=True,
        langfuse_public_key="pk-lf-test",
        langfuse_secret_key="sk-lf-test",
        ai_enabled=False,
    )
    monkeypatch.setattr(runner_module, "Settings", lambda: settings)
    monkeypatch.setattr(runner_module, "create_langfuse_client", lambda value: client)
    monkeypatch.setattr(runner_module, "LangfuseDatasetReader", lambda value: reader)

    assert main(["--case-ids", "M4-999"]) == 2
    assert "Unknown case id" in capsys.readouterr().err


def test_execute_requires_ai_enabled(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    dataset = FakeDataset([_item()])
    reader = SimpleNamespace(get_dataset=lambda name: dataset)
    client = SimpleNamespace(shutdown=lambda: None)
    settings = Settings(
        _env_file=None,
        langfuse_enabled=True,
        langfuse_public_key="pk-lf-test",
        langfuse_secret_key="sk-lf-test",
        ai_enabled=False,
    )
    monkeypatch.setattr(runner_module, "Settings", lambda: settings)
    monkeypatch.setattr(runner_module, "create_langfuse_client", lambda value: client)
    monkeypatch.setattr(runner_module, "LangfuseDatasetReader", lambda value: reader)

    assert main(["--execute"]) == 2
    assert "AI analysis is disabled" in capsys.readouterr().err
