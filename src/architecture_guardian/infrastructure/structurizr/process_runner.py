"""Controlled external process execution without a shell."""

from __future__ import annotations

import asyncio
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from architecture_guardian.application.exceptions import LoadErrorCode, StructurizrToolError

_ALLOWED_ENVIRONMENT_KEYS = {
    "PATH",
    "JAVA_HOME",
    "SYSTEMROOT",
    "WINDIR",
    "TEMP",
    "TMP",
    "TMPDIR",
    "LANG",
    "LC_ALL",
    "HOME",
    "USERPROFILE",
}


@dataclass(frozen=True, slots=True)
class ProcessResult:
    """Captured result of an external process."""

    returncode: int
    stdout: str
    stderr: str


class ProcessRunner(Protocol):
    """Port for running an external command without a shell."""

    async def run(
        self,
        command: Sequence[str],
        *,
        cwd: Path,
        timeout_seconds: float,
    ) -> ProcessResult:
        """Run a command and capture its output."""
        ...


def _minimal_environment() -> Mapping[str, str]:
    return {
        key: value for key, value in os.environ.items() if key.upper() in _ALLOWED_ENVIRONMENT_KEYS
    }


class SubprocessProcessRunner:
    """Run commands with ``asyncio.create_subprocess_exec`` and no shell."""

    def __init__(self, max_output_bytes: int = 1_000_000) -> None:
        self._max_output_bytes = max_output_bytes

    async def run(
        self,
        command: Sequence[str],
        *,
        cwd: Path,
        timeout_seconds: float,
    ) -> ProcessResult:
        try:
            process = await asyncio.create_subprocess_exec(
                *command,
                cwd=str(cwd),
                env=dict(_minimal_environment()),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except FileNotFoundError as exc:
            raise StructurizrToolError(
                LoadErrorCode.PROCESS_START_FAILED,
                "Unable to start the Structurizr process.",
            ) from exc

        try:
            stdout_bytes, stderr_bytes = await asyncio.wait_for(
                process.communicate(),
                timeout=timeout_seconds,
            )
        except TimeoutError as exc:
            process.kill()
            await process.wait()
            raise StructurizrToolError(
                LoadErrorCode.STRUCTURIZR_TIMEOUT,
                "Structurizr process timed out.",
            ) from exc

        if len(stdout_bytes) > self._max_output_bytes or len(stderr_bytes) > self._max_output_bytes:
            raise StructurizrToolError(
                LoadErrorCode.PROCESS_OUTPUT_TOO_LARGE,
                "Structurizr process output exceeded the configured limit.",
            )

        returncode = process.returncode
        if returncode is None:
            raise StructurizrToolError(
                LoadErrorCode.STRUCTURIZR_EXECUTION_FAILED,
                "Structurizr process did not return an exit code.",
            )

        return ProcessResult(
            returncode=returncode,
            stdout=stdout_bytes.decode("utf-8", errors="replace"),
            stderr=stderr_bytes.decode("utf-8", errors="replace"),
        )
