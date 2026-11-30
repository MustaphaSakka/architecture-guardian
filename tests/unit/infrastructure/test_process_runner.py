"""Unit tests for controlled subprocess execution."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from architecture_guardian.application.exceptions import LoadErrorCode, StructurizrToolError
from architecture_guardian.infrastructure.structurizr.process_runner import (
    SubprocessProcessRunner,
)


async def test_successful_process_captures_stdout(tmp_path: Path) -> None:
    result = await SubprocessProcessRunner().run(
        [sys.executable, "-c", "print('ok')"],
        cwd=tmp_path,
        timeout_seconds=10,
    )

    assert result.returncode == 0
    assert "ok" in result.stdout


async def test_non_zero_exit_is_returned(tmp_path: Path) -> None:
    result = await SubprocessProcessRunner().run(
        [sys.executable, "-c", "raise SystemExit(3)"],
        cwd=tmp_path,
        timeout_seconds=10,
    )

    assert result.returncode == 3


async def test_timeout_kills_process(tmp_path: Path) -> None:
    with pytest.raises(StructurizrToolError) as error:
        await SubprocessProcessRunner().run(
            [sys.executable, "-c", "import time; time.sleep(2)"],
            cwd=tmp_path,
            timeout_seconds=0.1,
        )

    assert error.value.code is LoadErrorCode.STRUCTURIZR_TIMEOUT


async def test_missing_executable_is_reported(tmp_path: Path) -> None:
    with pytest.raises(StructurizrToolError) as error:
        await SubprocessProcessRunner().run(
            ["definitely-not-an-executable-architecture-guardian"],
            cwd=tmp_path,
            timeout_seconds=10,
        )

    assert error.value.code is LoadErrorCode.PROCESS_START_FAILED


async def test_output_limit_is_enforced(tmp_path: Path) -> None:
    with pytest.raises(StructurizrToolError) as error:
        await SubprocessProcessRunner(max_output_bytes=10).run(
            [sys.executable, "-c", "print('x' * 100)"],
            cwd=tmp_path,
            timeout_seconds=10,
        )

    assert error.value.code is LoadErrorCode.PROCESS_OUTPUT_TOO_LARGE
