"""CLI integration tests through the real console module and WAR."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from architecture_guardian.infrastructure.config import Settings

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_WAR = Settings().structurizr_war_path.resolve()

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not _WAR.is_file() or shutil.which("java") is None,
        reason="Structurizr WAR or Java is not available",
    ),
]


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(  # noqa: S603 - fixed interpreter and arguments
        [sys.executable, "-m", "architecture_guardian.bootstrap.cli", *args],
        cwd=_PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=240,
        check=False,
    )


def test_evaluate_json_returns_gate_pass() -> None:
    result = _run("evaluate", "workspace.dsl", "--format", "json")

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["schema_version"] == "1.1"
    assert payload["analysis_type"] == "evaluate"
    assert payload["deterministic_validation"]["quality_gate"]["status"] == "PASS"


def test_load_markdown_is_the_default_output() -> None:
    result = _run("load", "workspace.dsl")

    assert result.returncode == 0, result.stderr
    assert "# Architecture Guardian — Rapport de chargement" in result.stdout


def test_analyze_no_ai_returns_skipped_analysis() -> None:
    result = _run("analyze", "workspace.dsl", "--no-ai", "--format", "json")

    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["ai_analysis"]["status"] == "SKIPPED"
    assert payload["ai_analysis"]["error_code"] == "AI_DISABLED"
    assert payload["deterministic_validation"]["quality_gate"]["status"] == "PASS"


def test_gate_fail_returns_exit_code_one() -> None:
    result = _run(
        "evaluate",
        "examples/interventions-non-compliant.dsl",
        "--format",
        "json",
    )

    assert result.returncode == 1, result.stderr
    payload = json.loads(result.stdout)
    assert payload["deterministic_validation"]["quality_gate"]["status"] == "FAIL"


def test_missing_workspace_returns_exit_code_two() -> None:
    result = _run("load", "missing.dsl")

    assert result.returncode == 2
    assert "WORKSPACE_NOT_FOUND" in result.stderr
    assert result.stdout == ""
