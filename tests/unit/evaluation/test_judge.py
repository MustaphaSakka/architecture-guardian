"""Tests for the optional LLM-as-a-judge adapter."""

from __future__ import annotations

import json
from collections.abc import Mapping

import pytest
from pydantic import SecretStr

from architecture_guardian.evaluation.judge import (
    JudgeConfig,
    JudgeError,
    OpenCodeGoJudge,
)
from architecture_guardian.evaluation.models import ActualRisk, ExpectedRisk
from architecture_guardian.infrastructure.ai.http import HttpResponse
from tests.unit.evaluation.helpers import make_result


class FakeTransport:
    def __init__(self, response: HttpResponse | Exception) -> None:
        self.response = response
        self.calls: list[tuple[str, Mapping[str, str], Mapping[str, object], float]] = []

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


def _config(*, api_key: str | None = "test-key") -> JudgeConfig:
    return JudgeConfig(
        api_key=SecretStr(api_key) if api_key else None,
        base_url="https://opencode.ai/zen/go/v1",
        model="judge-model",
        timeout_seconds=30.0,
        max_output_tokens=256,
        prompt_version="judge-v1",
        user_agent="architecture-guardian/0.1.0",
    )


def _expected() -> ExpectedRisk:
    return ExpectedRisk(
        title="Accès direct à la base",
        category="architecture",
        evidence="portal -> database",
        severity="HIGH",
        recommendation="Introduire une couche API.",
    )


def _actual() -> ActualRisk:
    report = make_result().analysis
    assert report is not None
    return report.risks[0]


def _response(content: str) -> HttpResponse:
    return HttpResponse(
        status_code=200,
        body=json.dumps({"choices": [{"message": {"content": content}}]}),
    )


async def test_judge_parses_valid_response() -> None:
    transport = FakeTransport(
        _response('{"score": 4, "justification": "Pertinente et actionnable.", "confidence": 0.9}')
    )
    judge = OpenCodeGoJudge(_config(), transport=transport)

    score = await judge.score(
        expected_risk=_expected(),
        actual_risk=_actual(),
        case_id="M4-001",
    )

    assert score.score == 4
    assert score.confidence == 0.9
    assert transport.calls[0][0].endswith("/chat/completions")
    assert transport.calls[0][1]["Authorization"].startswith("Bearer ")


async def test_judge_rejects_invalid_json() -> None:
    judge = OpenCodeGoJudge(_config(), transport=FakeTransport(_response("not json")))

    with pytest.raises(JudgeError, match="schema"):
        await judge.score(
            expected_risk=_expected(),
            actual_risk=_actual(),
            case_id="M4-001",
        )


async def test_judge_rejects_missing_key() -> None:
    judge = OpenCodeGoJudge(_config(api_key=None), transport=FakeTransport(_response("{}")))

    with pytest.raises(JudgeError, match="API key"):
        await judge.score(
            expected_risk=_expected(),
            actual_risk=_actual(),
            case_id="M4-001",
        )


async def test_judge_rejects_http_error() -> None:
    judge = OpenCodeGoJudge(
        _config(),
        transport=FakeTransport(HttpResponse(status_code=500, body="error")),
    )

    with pytest.raises(JudgeError, match="HTTP 500"):
        await judge.score(
            expected_risk=_expected(),
            actual_risk=_actual(),
            case_id="M4-001",
        )


def test_invalid_judge_config_is_rejected() -> None:
    with pytest.raises(ValueError, match="base URL"):
        JudgeConfig(
            api_key=SecretStr("key"),
            base_url="not-a-url",
            model="judge",
            timeout_seconds=1,
            max_output_tokens=10,
            prompt_version="judge-v1",
            user_agent="agent",
        )
