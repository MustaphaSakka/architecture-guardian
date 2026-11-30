"""Structurizr-backed implementation of the architecture loader port."""

from __future__ import annotations

import logging
import shutil
import tempfile
from pathlib import Path

from architecture_guardian.application.dto import LoadedArchitecture, WorkspaceSource
from architecture_guardian.application.exceptions import (
    JsonMappingError,
    LoadErrorCode,
    StructurizrExportError,
    StructurizrToolError,
    StructurizrValidationError,
    WorkspaceAccessError,
)
from architecture_guardian.infrastructure.structurizr.integrity import verify_war_integrity
from architecture_guardian.infrastructure.structurizr.mapper import JsonWorkspaceMapper
from architecture_guardian.infrastructure.structurizr.process_runner import (
    ProcessRunner,
    SubprocessProcessRunner,
)
from architecture_guardian.infrastructure.structurizr.version import STRUCTURIZR_VERSION

logger = logging.getLogger(__name__)


class StructurizrArchitectureLoader:
    """Validate and export a DSL with Structurizr, then map the JSON export."""

    def __init__(
        self,
        *,
        war_path: Path,
        war_sha256: str,
        allowed_root: Path,
        java_executable: str = "java",
        timeout_seconds: float = 60.0,
        max_dsl_bytes: int = 1_000_000,
        max_export_json_bytes: int = 10_000_000,
        process_runner: ProcessRunner | None = None,
        mapper: JsonWorkspaceMapper | None = None,
        verify_war: bool = True,
    ) -> None:
        self._war_path = Path(war_path).expanduser().resolve()
        self._war_sha256 = war_sha256
        self._allowed_root = Path(allowed_root).expanduser().resolve()
        self._java_executable = java_executable
        self._timeout_seconds = timeout_seconds
        self._max_dsl_bytes = max_dsl_bytes
        self._max_export_json_bytes = max_export_json_bytes
        self._process_runner = process_runner or SubprocessProcessRunner()
        self._mapper = mapper or JsonWorkspaceMapper()
        self._verify_war = verify_war
        self._war_signature: tuple[int, int] | None = None

    async def load(self, source: WorkspaceSource) -> LoadedArchitecture:
        """Load, validate, export and map a workspace."""
        workspace_path = self._resolve_workspace_path(source)
        self._ensure_war()
        java_executable = self._resolve_java_executable()

        with tempfile.TemporaryDirectory(prefix="architecture-guardian-") as temporary:
            temporary_path = Path(temporary)
            await self._run_structurizr(
                [
                    java_executable,
                    "-jar",
                    str(self._war_path),
                    "validate",
                    "-workspace",
                    str(workspace_path),
                ],
                cwd=temporary_path,
                failure_code=LoadErrorCode.DSL_VALIDATION_FAILED,
                failure_class=StructurizrValidationError,
            )

            export_dir = temporary_path / "export"
            export_dir.mkdir()
            await self._run_structurizr(
                [
                    java_executable,
                    "-jar",
                    str(self._war_path),
                    "export",
                    "-workspace",
                    str(workspace_path),
                    "-format",
                    "json",
                    "-output",
                    str(export_dir),
                ],
                cwd=temporary_path,
                failure_code=LoadErrorCode.EXPORT_FAILED,
                failure_class=StructurizrExportError,
            )

            json_files = sorted(export_dir.glob("*.json"))
            if not json_files:
                raise StructurizrExportError(
                    LoadErrorCode.EXPORT_OUTPUT_MISSING,
                    "Structurizr did not produce a JSON export.",
                )
            if len(json_files) > 1:
                raise StructurizrExportError(
                    LoadErrorCode.EXPORT_OUTPUT_AMBIGUOUS,
                    "Structurizr produced more than one JSON export.",
                )
            json_path = json_files[0]
            if json_path.stat().st_size > self._max_export_json_bytes:
                raise StructurizrExportError(
                    LoadErrorCode.EXPORT_TOO_LARGE,
                    "Structurizr JSON export exceeded the configured limit.",
                )
            try:
                json_text = json_path.read_text(encoding="utf-8")
            except OSError as exc:
                raise JsonMappingError(
                    LoadErrorCode.JSON_INVALID,
                    "Unable to read the Structurizr JSON export.",
                ) from exc

            mapping_result = self._mapper.map_json_text(json_text)

        return LoadedArchitecture(
            source=source,
            workspace=mapping_result.workspace,
            diagnostics=mapping_result.diagnostics,
            structurizr_version=STRUCTURIZR_VERSION,
        )

    def _resolve_workspace_path(self, source: WorkspaceSource) -> Path:
        raw_path = Path(source.path)
        if raw_path.is_absolute():
            raise WorkspaceAccessError(
                LoadErrorCode.WORKSPACE_PATH_NOT_ALLOWED,
                "Workspace path must be relative to the allowed workspace root.",
            )
        if raw_path.suffix.lower() != ".dsl":
            raise WorkspaceAccessError(
                LoadErrorCode.WORKSPACE_EXTENSION_NOT_ALLOWED,
                "Workspace path must reference a .dsl file.",
            )
        try:
            candidate = (self._allowed_root / raw_path).resolve(strict=True)
        except (FileNotFoundError, OSError) as exc:
            raise WorkspaceAccessError(
                LoadErrorCode.WORKSPACE_NOT_FOUND,
                "Workspace file was not found.",
            ) from exc
        if not candidate.is_relative_to(self._allowed_root):
            raise WorkspaceAccessError(
                LoadErrorCode.WORKSPACE_PATH_NOT_ALLOWED,
                "Workspace path is outside the allowed workspace root.",
            )
        if not candidate.is_file():
            raise WorkspaceAccessError(
                LoadErrorCode.WORKSPACE_NOT_FOUND,
                "Workspace file was not found.",
            )
        if candidate.stat().st_size > self._max_dsl_bytes:
            raise WorkspaceAccessError(
                LoadErrorCode.WORKSPACE_TOO_LARGE,
                "Workspace file exceeded the configured limit.",
            )
        return candidate

    def _ensure_war(self) -> None:
        if not self._war_path.is_file():
            raise StructurizrToolError(
                LoadErrorCode.STRUCTURIZR_WAR_NOT_FOUND,
                "Structurizr WAR not found.",
            )
        if not self._verify_war:
            return
        stat = self._war_path.stat()
        signature = (stat.st_mtime_ns, stat.st_size)
        if signature == self._war_signature:
            return
        verify_war_integrity(self._war_path, self._war_sha256)
        self._war_signature = signature

    def _resolve_java_executable(self) -> str:
        java_executable = shutil.which(self._java_executable)
        if java_executable is None:
            raise StructurizrToolError(
                LoadErrorCode.JAVA_NOT_FOUND,
                "Java executable was not found.",
            )
        return java_executable

    async def _run_structurizr(
        self,
        command: list[str],
        *,
        cwd: Path,
        failure_code: LoadErrorCode,
        failure_class: type[StructurizrValidationError] | type[StructurizrExportError],
    ) -> None:
        result = await self._process_runner.run(
            command,
            cwd=cwd,
            timeout_seconds=self._timeout_seconds,
        )
        if result.returncode == 0:
            return
        logger.debug(
            "Structurizr command failed with exit code %s: %s",
            result.returncode,
            result.stderr[:2000],
        )
        raise failure_class(failure_code, "Structurizr command failed.")
