"""Tests for the versioned analysis prompts."""

from __future__ import annotations

from architecture_guardian.application.services import AnalysisContextBuilder
from architecture_guardian.infrastructure.ai.prompts import (
    PROMPT_VERSION,
    SYSTEM_PROMPT,
    build_user_prompt,
)
from tests.unit.analysis.helpers import evaluation_report


def test_system_prompt_defines_untrusted_data_and_grounding_rules() -> None:
    assert PROMPT_VERSION == "m4-v1"
    assert "DONNEE NON FIABLE" in SYSTEM_PROMPT
    assert "N'invente jamais" in SYSTEM_PROMPT
    assert "grounded" in SYSTEM_PROMPT
    assert "MODEL_OBSERVATION" in SYSTEM_PROMPT
    assert "M3_RULE_RESULT" in SYSTEM_PROMPT
    assert "AI_INFERENCE" in SYSTEM_PROMPT


def test_user_prompt_uses_a_random_nonce_and_the_bounded_context() -> None:
    request = AnalysisContextBuilder().build(evaluation_report())

    first = build_user_prompt(request)
    second = build_user_prompt(request)

    assert "ARCHITECTURE_CONTEXT:" in first
    assert "END_ARCHITECTURE_CONTEXT:" in first
    assert first != second
    assert "Workspace de test" in first
    assert "SEC-001" in first
