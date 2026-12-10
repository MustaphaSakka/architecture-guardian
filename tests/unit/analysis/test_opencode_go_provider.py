"""Network-free tests for the OpenCode Go adapter."""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

import httpx2
import pytest
from pydantic import SecretStr

from architecture_guardian.application.services import AnalysisContextBuilder
from architecture_guardian.application.services.analysis_payload import analysis_request_json
from architecture_guardian.domain.analysis import (
    AnalysisErrorCode,
    AnalysisStatus,
    ArchitectureAnalysisRequest,
)
from architecture_guardian.infrastructure.ai import (
    OpenCodeGoArchitectureAnalysisProvider,
    OpenCodeGoConfig,
)
from architecture_guardian.infrastructure.ai import opencode_go as provider_module
from architecture_guardian.infrastructure.ai.http import HttpResponse
from tests.unit.analysis.helpers import evaluation_report


class FakeTransport:
    def __init__(self, response: HttpResponse | Exception) -> None:
        self.response = response
        self.calls: list[tuple[str, dict[str, str], dict[str, object], float]] = []

    async def post(
        self,
        url: str,
        *,
        headers: Mapping[str, str],
        payload: Mapping[str, object],
        timeout_seconds: float,
    ) -> HttpResponse:
        self.calls.append((url, dict(headers), dict(payload), timeout_seconds))
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def _config() -> OpenCodeGoConfig:
    return OpenCodeGoConfig(
        api_key=SecretStr("test-key"),
        base_url="https://opencode.ai/zen/go/v1",
        model="deepseek-v4.1-flash",
        timeout_seconds=300.0,
        max_output_tokens=16_000,
        response_format="none",
        prompt_version="m4-v1",
        user_agent="architecture-guardian/0.1.0",
    )


def _request() -> ArchitectureAnalysisRequest:
    return AnalysisContextBuilder().build(evaluation_report())


def _valid_payload() -> dict[str, Any]:
    return {
        "summary": "Synthese qualitative",
        "overall_assessment": "CONCERNS",
        "risks": [
            {
                "id": "RISK-001",
                "title": "Risque",
                "description": "Description du risque",
                "severity": "HIGH",
                "confidence": 0.8,
                "recommendation": "Corriger",
                "affected_element_ids": ["api"],
                "affected_relationship_ids": ["rel-api-db"],
                "related_rule_ids": ["SEC-001"],
                "evidence": [
                    {
                        "source": "M3_RULE_RESULT",
                        "description": "Regle SEC-001 en echec",
                        "element_id": None,
                        "relationship_id": None,
                        "rule_id": "SEC-001",
                    }
                ],
            }
        ],
        "recommendations": [
            {
                "id": "REC-001",
                "title": "Recommandation",
                "description": "Description de la recommandation",
                "priority": "HIGH",
                "related_risk_ids": ["RISK-001"],
                "related_rule_ids": ["SEC-001"],
                "affected_element_ids": ["api"],
                "affected_relationship_ids": [],
                "evidence": [],
            }
        ],
        "observations": [
            {
                "id": "OBS-001",
                "text": "Constat",
                "source": "MODEL_OBSERVATION",
                "element_ids": ["api"],
                "relationship_ids": [],
                "rule_ids": [],
            }
        ],
        "hypotheses": [
            {
                "id": "HYP-001",
                "text": "Hypothese",
                "rationale": "Justification",
                "element_ids": ["api"],
                "relationship_ids": [],
                "rule_ids": [],
            }
        ],
        "missing_information": [
            {
                "id": "MISS-001",
                "description": "Information absente",
                "impact": "Impact",
                "element_ids": ["sys"],
                "relationship_ids": [],
                "rule_ids": [],
            }
        ],
    }


def _content(payload: dict[str, Any] | None = None) -> str:
    return json.dumps(payload if payload is not None else _valid_payload())


def _body(
    content: str,
    *,
    finish_reason: str = "stop",
    usage: dict[str, Any] | None = None,
) -> str:
    return json.dumps(
        {
            "choices": [
                {
                    "message": {
                        "content": content,
                        "reasoning_content": "internal reasoning",
                    },
                    "finish_reason": finish_reason,
                }
            ],
            "usage": usage
            if usage is not None
            else {
                "prompt_tokens": 10,
                "completion_tokens": 20,
                "total_tokens": 30,
                "completion_tokens_details": {"reasoning_tokens": 12},
            },
        }
    )


async def test_missing_key_returns_not_configured_without_network_call() -> None:
    transport = FakeTransport(HttpResponse(200, _body(_content())))
    provider = OpenCodeGoArchitectureAnalysisProvider(
        replace(_config(), api_key=None),
        transport=transport,
    )

    report = await provider.analyze(_request())

    assert report.status is AnalysisStatus.FAILED
    assert report.error_code is AnalysisErrorCode.AI_NOT_CONFIGURED
    assert report.metadata.context_characters == 0
    assert transport.calls == []


async def test_posts_one_request_with_required_headers_and_payload() -> None:
    transport = FakeTransport(HttpResponse(200, _body(_content())))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    await provider.analyze(_request())

    assert len(transport.calls) == 1
    url, headers, payload, timeout_seconds = transport.calls[0]
    assert url == "https://opencode.ai/zen/go/v1/chat/completions"
    assert headers["Authorization"] == "Bearer test-key"
    assert headers["User-Agent"] == "architecture-guardian/0.1.0"
    assert headers["x-opencode-session"]
    assert timeout_seconds == 300.0
    assert payload["model"] == "deepseek-v4.1-flash"
    assert payload["max_tokens"] == 16_000
    assert "max_completion_tokens" not in payload
    assert payload["temperature"] == 0.1
    assert "response_format" not in payload
    assert "tools" not in payload
    assert "stream" not in payload
    messages = payload["messages"]
    assert isinstance(messages, list)
    assert [message["role"] for message in messages] == ["system", "user"]
    assert "test-key" not in json.dumps(payload)


async def test_json_object_response_format_is_optional() -> None:
    transport = FakeTransport(HttpResponse(200, _body(_content())))
    provider = OpenCodeGoArchitectureAnalysisProvider(
        replace(_config(), response_format="json_object"),
        transport=transport,
    )

    await provider.analyze(_request())

    assert transport.calls[0][2]["response_format"] == {"type": "json_object"}


async def test_success_parses_structured_report_and_ignores_reasoning() -> None:
    transport = FakeTransport(HttpResponse(200, _body(_content())))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)
    request = _request()

    report = await provider.analyze(request)

    assert report.status is AnalysisStatus.COMPLETED
    assert report.metadata.context_characters == len(analysis_request_json(request))
    assert report.metadata.context_characters > 0
    assert report.summary == "Synthese qualitative"
    assert report.overall_assessment is not None
    assert report.overall_assessment.value == "CONCERNS"
    assert len(report.risks) == 1
    assert report.risks[0].grounded is False
    assert report.risks[0].evidence[0].rule_id == "SEC-001"
    assert report.metadata.provider == "opencode_go"
    assert report.metadata.model == "deepseek-v4.1-flash"
    assert report.metadata.input_tokens == 10
    assert report.metadata.output_tokens == 20
    assert report.metadata.total_tokens == 30
    assert report.metadata.reasoning_tokens == 12
    assert report.metadata.finish_reason == "stop"
    assert report.metadata.content_characters == len(_content())
    assert report.metadata.reasoning_characters == len("internal reasoning")
    assert report.metadata.max_output_tokens == 16_000
    assert "internal reasoning" not in report.summary


async def test_markdown_fence_is_tolerated_but_schema_remains_strict() -> None:
    transport = FakeTransport(HttpResponse(200, _body(f"```json\n{_content()}\n```")))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    report = await provider.analyze(_request())

    assert report.status is AnalysisStatus.COMPLETED


async def test_extra_schema_field_is_rejected() -> None:
    payload = _valid_payload()
    payload["risks"][0]["grounded"] = True
    transport = FakeTransport(HttpResponse(200, _body(_content(payload))))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    report = await provider.analyze(_request())

    assert report.status is AnalysisStatus.FAILED
    assert report.error_code is AnalysisErrorCode.AI_INVALID_RESPONSE


async def test_missing_required_field_is_rejected() -> None:
    payload = _valid_payload()
    del payload["summary"]
    transport = FakeTransport(HttpResponse(200, _body(_content(payload))))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    report = await provider.analyze(_request())

    assert report.status is AnalysisStatus.FAILED
    assert report.error_code is AnalysisErrorCode.AI_INVALID_RESPONSE


async def test_risk_without_evidence_is_rejected() -> None:
    payload = _valid_payload()
    payload["risks"][0]["evidence"] = []
    transport = FakeTransport(HttpResponse(200, _body(_content(payload))))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    report = await provider.analyze(_request())

    assert report.status is AnalysisStatus.FAILED
    assert report.error_code is AnalysisErrorCode.AI_INVALID_RESPONSE


async def test_invalid_json_is_rejected() -> None:
    transport = FakeTransport(HttpResponse(200, _body("not-json")))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    report = await provider.analyze(_request())

    assert report.error_code is AnalysisErrorCode.AI_INVALID_RESPONSE


@pytest.mark.parametrize(
    ("status_code", "expected"),
    [
        (401, AnalysisErrorCode.AI_AUTHENTICATION_FAILED),
        (403, AnalysisErrorCode.AI_AUTHENTICATION_FAILED),
        (429, AnalysisErrorCode.AI_RATE_LIMITED),
        (400, AnalysisErrorCode.AI_INVALID_RESPONSE),
        (404, AnalysisErrorCode.AI_PROVIDER_UNAVAILABLE),
        (500, AnalysisErrorCode.AI_PROVIDER_UNAVAILABLE),
        (504, AnalysisErrorCode.AI_TIMEOUT),
    ],
)
async def test_http_errors_are_mapped_without_retry(
    status_code: int,
    expected: AnalysisErrorCode,
) -> None:
    transport = FakeTransport(HttpResponse(status_code, "sensitive provider body"))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    report = await provider.analyze(_request())

    assert report.status is AnalysisStatus.FAILED
    assert report.error_code is expected
    assert report.metadata.context_characters > 0
    assert len(transport.calls) == 1
    assert "sensitive provider body" not in (report.error_message or "")
    assert "test-key" not in (report.error_message or "")


async def test_timeout_is_mapped() -> None:
    transport = FakeTransport(httpx2.TimeoutException("timeout"))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    report = await provider.analyze(_request())

    assert report.error_code is AnalysisErrorCode.AI_TIMEOUT


async def test_connection_error_is_mapped() -> None:
    transport = FakeTransport(httpx2.ConnectError("connection refused"))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    report = await provider.analyze(_request())

    assert report.error_code is AnalysisErrorCode.AI_PROVIDER_UNAVAILABLE


async def test_content_filter_is_refused_with_diagnostics() -> None:
    transport = FakeTransport(HttpResponse(200, _body(_content(), finish_reason="content_filter")))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    report = await provider.analyze(_request())

    assert report.status is AnalysisStatus.REFUSED
    assert report.error_code is AnalysisErrorCode.AI_REFUSED
    assert report.metadata.finish_reason == "content_filter"
    assert report.metadata.input_tokens == 10
    assert report.metadata.output_tokens == 20
    assert report.metadata.total_tokens == 30


async def test_length_finish_reason_preserves_usage_and_diagnostics() -> None:
    content = '{"summary": "tronque"'
    usage = {
        "prompt_tokens": 100,
        "completion_tokens": 16_000,
        "total_tokens": 16_100,
        "completion_tokens_details": {"reasoning_tokens": 15_500},
    }
    transport = FakeTransport(
        HttpResponse(200, _body(content, finish_reason="length", usage=usage))
    )
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    report = await provider.analyze(_request())

    assert report.status is AnalysisStatus.FAILED
    assert report.error_code is AnalysisErrorCode.AI_INVALID_RESPONSE
    assert report.metadata.finish_reason == "length"
    assert report.metadata.input_tokens == 100
    assert report.metadata.output_tokens == 16_000
    assert report.metadata.total_tokens == 16_100
    assert report.metadata.reasoning_tokens == 15_500
    assert report.metadata.content_characters == len(content)
    assert report.metadata.reasoning_characters == len("internal reasoning")
    assert report.metadata.max_output_tokens == 16_000
    assert report.metadata.duration_ms >= 0


async def test_empty_content_preserves_usage_and_reasoning_diagnostics() -> None:
    body = json.dumps(
        {
            "choices": [
                {
                    "message": {"content": "", "reasoning_content": "only reasoning"},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 50,
                "completion_tokens": 60,
                "total_tokens": 110,
                "completion_tokens_details": {"reasoning_tokens": 40},
            },
        }
    )
    transport = FakeTransport(HttpResponse(200, body))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    report = await provider.analyze(_request())

    assert report.error_code is AnalysisErrorCode.AI_INVALID_RESPONSE
    assert report.metadata.finish_reason == "stop"
    assert report.metadata.content_characters == 0
    assert report.metadata.reasoning_characters == len("only reasoning")
    assert report.metadata.input_tokens == 50
    assert report.metadata.output_tokens == 60
    assert report.metadata.total_tokens == 110
    assert report.metadata.reasoning_tokens == 40
    assert report.metadata.duration_ms >= 0


async def test_truncated_json_preserves_usage_and_diagnostics() -> None:
    content = '{"summary": "incomplet"'
    usage = {
        "prompt_tokens": 70,
        "completion_tokens": 80,
        "total_tokens": 150,
        "completion_tokens_details": {"reasoning_tokens": 20},
    }
    transport = FakeTransport(HttpResponse(200, _body(content, usage=usage)))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    report = await provider.analyze(_request())

    assert report.error_code is AnalysisErrorCode.AI_INVALID_RESPONSE
    assert report.metadata.finish_reason == "stop"
    assert report.metadata.content_characters == len(content)
    assert report.metadata.input_tokens == 70
    assert report.metadata.output_tokens == 80
    assert report.metadata.total_tokens == 150
    assert report.metadata.reasoning_tokens == 20


async def test_reasoning_tokens_direct_usage_field_is_supported() -> None:
    usage = {
        "prompt_tokens": 1,
        "completion_tokens": 2,
        "total_tokens": 3,
        "reasoning_tokens": 2,
    }
    transport = FakeTransport(HttpResponse(200, _body(_content(), usage=usage)))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    report = await provider.analyze(_request())

    assert report.status is AnalysisStatus.COMPLETED
    assert report.metadata.reasoning_tokens == 2


async def test_usage_absent_leaves_token_metadata_none() -> None:
    body = json.dumps(
        {
            "choices": [
                {
                    "message": {
                        "content": _content(),
                        "reasoning_content": "r",
                    },
                    "finish_reason": "stop",
                }
            ]
        }
    )
    transport = FakeTransport(HttpResponse(200, body))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)

    report = await provider.analyze(_request())

    assert report.status is AnalysisStatus.COMPLETED
    assert report.metadata.input_tokens is None
    assert report.metadata.output_tokens is None
    assert report.metadata.total_tokens is None
    assert report.metadata.reasoning_tokens is None
    assert report.metadata.finish_reason == "stop"
    assert report.metadata.content_characters == len(_content())
    assert report.metadata.reasoning_characters == 1


async def _run_payload(payload: dict[str, Any]) -> Any:
    transport = FakeTransport(HttpResponse(200, _body(_content(payload))))
    provider = OpenCodeGoArchitectureAnalysisProvider(_config(), transport=transport)
    return await provider.analyze(_request())


def _diagnostic_record(caplog: pytest.LogCaptureFixture) -> logging.LogRecord:
    return next(
        record for record in caplog.records if getattr(record, "diagnostic_code", None) is not None
    )


async def test_domain_evidence_without_rule_id_reports_structured_diagnostic(
    caplog: pytest.LogCaptureFixture,
) -> None:
    payload = _valid_payload()
    payload["risks"][0]["evidence"][0]["source"] = "M3_RULE_RESULT"
    payload["risks"][0]["evidence"][0]["rule_id"] = None

    with caplog.at_level(logging.WARNING, logger=provider_module.__name__):
        report = await _run_payload(payload)

    assert report.error_code is AnalysisErrorCode.AI_INVALID_RESPONSE
    assert report.error_message is not None
    assert "DOMAIN_EVIDENCE_M3_RULE_ID_REQUIRED" in report.error_message
    assert "evidence.rule_id" in report.error_message
    record = _diagnostic_record(caplog).__dict__
    assert record["provider"] == "opencode_go"
    assert record["model"] == "deepseek-v4.1-flash"
    assert record["validation_stage"] == "domain"
    assert record["error_code"] == "AI_INVALID_RESPONSE"
    assert record["invalid_fields"] == ["evidence.rule_id"]
    assert record["attempts"] == 1
    assert record["response_bytes"] > 0
    assert record["finish_reason"] == "stop"


async def test_domain_model_observation_without_reference_reports_diagnostic() -> None:
    payload = _valid_payload()
    evidence = payload["risks"][0]["evidence"][0]
    evidence["source"] = "MODEL_OBSERVATION"
    evidence["element_id"] = None
    evidence["relationship_id"] = None
    evidence["rule_id"] = None

    report = await _run_payload(payload)

    assert report.error_message is not None
    assert "DOMAIN_EVIDENCE_MODEL_REFERENCE_REQUIRED" in report.error_message


async def test_duplicate_ids_report_domain_diagnostic() -> None:
    payload = _valid_payload()
    payload["risks"].append(dict(payload["risks"][0]))

    report = await _run_payload(payload)

    assert report.error_message is not None
    assert "DOMAIN_DUPLICATE_ID" in report.error_message


async def test_whitespace_only_field_reports_domain_diagnostic() -> None:
    payload = _valid_payload()
    payload["summary"] = "   "

    report = await _run_payload(payload)

    assert report.error_message is not None
    assert "DOMAIN_EMPTY_FIELD" in report.error_message


async def test_schema_missing_field_reports_path() -> None:
    payload = _valid_payload()
    del payload["summary"]

    report = await _run_payload(payload)

    assert report.error_message is not None
    assert "SCHEMA_MISSING_FIELD" in report.error_message
    assert "summary" in report.error_message


async def test_schema_unknown_field_reports_path() -> None:
    payload = _valid_payload()
    payload["risks"][0]["grounded"] = True

    report = await _run_payload(payload)

    assert report.error_message is not None
    assert "SCHEMA_UNKNOWN_FIELD" in report.error_message
    assert "risks[0].grounded" in report.error_message


async def test_schema_invalid_enum_reports_path() -> None:
    payload = _valid_payload()
    payload["risks"][0]["severity"] = "URGENT"

    report = await _run_payload(payload)

    assert report.error_message is not None
    assert "SCHEMA_INVALID_ENUM" in report.error_message
    assert "risks[0].severity" in report.error_message


async def test_schema_diagnostic_does_not_leak_invalid_value(
    caplog: pytest.LogCaptureFixture,
) -> None:
    payload = _valid_payload()
    payload["risks"][0]["severity"] = "supersecret-value"

    with caplog.at_level(logging.WARNING, logger=provider_module.__name__):
        report = await _run_payload(payload)

    assert report.error_message is not None
    assert "supersecret-value" not in report.error_message
    assert "supersecret-value" not in caplog.text


def _capture_config(**overrides: Any) -> OpenCodeGoConfig:
    values: dict[str, Any] = {
        "environment": "development",
        "capture_raw_response": True,
        "raw_response_dir": Path("reports") / "diagnostics",
        "raw_response_max_bytes": 10_000,
    }
    values.update(overrides)
    return replace(_config(), **values)


def _captured_files(root: Path) -> list[Path]:
    return sorted((root / "reports" / "diagnostics").glob("*.txt"))


async def test_raw_capture_writes_redacted_file_in_development(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    body = _body("Authorization: Bearer abcdefgh12345678")
    provider = OpenCodeGoArchitectureAnalysisProvider(
        _capture_config(),
        transport=FakeTransport(HttpResponse(200, body)),
    )

    report = await provider.analyze(_request())

    files = _captured_files(tmp_path)
    assert len(files) == 1
    content = files[0].read_text(encoding="utf-8")
    assert "abcdefgh12345678" not in content
    assert "provider=opencode_go" in content
    assert "model=deepseek-v4.1-flash" in content
    assert "environment=development" in content
    assert "truncated=false" in content
    assert report.error_message is not None
    assert "abcdefgh12345678" not in report.error_message
    assert "abcdefgh12345678" not in report.summary


async def test_raw_capture_is_disabled_by_default(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    provider = OpenCodeGoArchitectureAnalysisProvider(
        replace(_config(), environment="development", capture_raw_response=False),
        transport=FakeTransport(HttpResponse(200, _body(_content()))),
    )

    await provider.analyze(_request())

    assert _captured_files(tmp_path) == []


async def test_raw_capture_is_refused_outside_development(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    provider = OpenCodeGoArchitectureAnalysisProvider(
        _capture_config(environment="production"),
        transport=FakeTransport(HttpResponse(200, _body(_content()))),
    )

    await provider.analyze(_request())

    assert _captured_files(tmp_path) == []


async def test_raw_capture_is_truncated(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    body = "x" * 500
    provider = OpenCodeGoArchitectureAnalysisProvider(
        _capture_config(raw_response_max_bytes=30),
        transport=FakeTransport(HttpResponse(200, body)),
    )

    await provider.analyze(_request())

    files = _captured_files(tmp_path)
    assert len(files) == 1
    content = files[0].read_text(encoding="utf-8")
    assert "truncated=true" in content
    captured_payload = content.split("---\n", 1)[1]
    assert len(captured_payload) <= 30


async def test_raw_capture_refuses_directory_outside_reports(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.chdir(tmp_path)
    provider = OpenCodeGoArchitectureAnalysisProvider(
        _capture_config(raw_response_dir=tmp_path / "outside"),
        transport=FakeTransport(HttpResponse(200, _body(_content()))),
    )

    with caplog.at_level(logging.WARNING, logger=provider_module.__name__):
        await provider.analyze(_request())

    assert _captured_files(tmp_path) == []
    assert "outside reports" in caplog.text


async def test_raw_capture_is_disabled_when_redaction_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.chdir(tmp_path)

    def failing_redaction(value: str) -> str:
        raise RuntimeError("redaction failed")

    monkeypatch.setattr(provider_module, "redact_sensitive_data", failing_redaction)
    provider = OpenCodeGoArchitectureAnalysisProvider(
        _capture_config(),
        transport=FakeTransport(HttpResponse(200, _body(_content()))),
    )

    with caplog.at_level(logging.WARNING, logger=provider_module.__name__):
        await provider.analyze(_request())

    assert _captured_files(tmp_path) == []
    assert "capture failed" in caplog.text
