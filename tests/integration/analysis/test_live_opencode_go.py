"""Live OpenCode Go test, never enabled automatically.

Run explicitly with:
    GUARDIAN_AI_LIVE_TESTS=true OPENCODE_API_KEY=... uv run pytest -m live_ai
"""

from __future__ import annotations

import os

import pytest

from architecture_guardian.application.services import AnalysisContextBuilder
from architecture_guardian.application.services.analysis_payload import analysis_request_json
from architecture_guardian.domain.analysis import AnalysisStatus
from architecture_guardian.infrastructure.ai import (
    OpenCodeGoArchitectureAnalysisProvider,
    OpenCodeGoConfig,
)
from architecture_guardian.infrastructure.config import Settings
from tests.unit.analysis.helpers import evaluation_report

_LIVE_ENABLED = os.environ.get("GUARDIAN_AI_LIVE_TESTS", "").strip().lower() == "true"
_KEY_PRESENT = bool(os.environ.get("OPENCODE_API_KEY", "").strip())

pytestmark = [
    pytest.mark.live_ai,
    pytest.mark.integration,
    pytest.mark.skipif(
        not _LIVE_ENABLED or not _KEY_PRESENT,
        reason="live AI tests require GUARDIAN_AI_LIVE_TESTS=true and OPENCODE_API_KEY",
    ),
]


async def test_live_opencode_go_analysis() -> None:
    settings = Settings()
    provider = OpenCodeGoArchitectureAnalysisProvider(
        OpenCodeGoConfig(
            api_key=settings.opencode_api_key,
            base_url=settings.ai_base_url,
            model=settings.ai_model,
            timeout_seconds=settings.ai_timeout_seconds,
            max_output_tokens=settings.ai_max_output_tokens,
            response_format=settings.ai_response_format,
            prompt_version=settings.ai_prompt_version,
            user_agent=f"{settings.app_name}/{settings.app_version}",
        )
    )
    request = AnalysisContextBuilder().build(evaluation_report())

    report = await provider.analyze(request)

    diagnostics = (
        f"max_output_tokens={report.metadata.max_output_tokens}, "
        f"finish_reason={report.metadata.finish_reason}, "
        f"input_tokens={report.metadata.input_tokens}, "
        f"output_tokens={report.metadata.output_tokens}, "
        f"total_tokens={report.metadata.total_tokens}, "
        f"reasoning_tokens={report.metadata.reasoning_tokens}, "
        f"content_characters={report.metadata.content_characters}, "
        f"reasoning_characters={report.metadata.reasoning_characters}"
    )
    assert report.status is AnalysisStatus.COMPLETED, f"{report.error_message} ({diagnostics})"
    assert report.summary.strip()
    assert report.metadata.provider == "opencode_go"
    assert report.metadata.max_output_tokens == settings.ai_max_output_tokens
    assert report.metadata.context_characters == len(analysis_request_json(request))
    assert report.metadata.context_characters > 0
    assert settings.opencode_api_key is not None
    assert settings.opencode_api_key.get_secret_value() not in repr(report)
