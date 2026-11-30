"""Unit tests for the Structurizr loader orchestration and path security."""

from __future__ import annotations

import os
from collections.abc import Sequence
from pathlib import Path

import pytest

from architecture_guardian.application.dto import WorkspaceSource
from architecture_guardian.application.exceptions import (
    JsonMappingError,
    LoadErrorCode,
    StructurizrExportError,
    StructurizrToolError,
    StructurizrValidationError,
    WorkspaceAccessError,
)
from architecture_guardian.infrastructure.structurizr.loader import StructurizrArchitectureLoader
from architecture_guardian.infrastructure.structurizr.process_runner import ProcessResult
from architecture_guardian.infrastructure.structurizr.version import STRUCTURIZR_VERSION

_FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "structurizr"
_COMPLETE_JSON = (_FIXTURES / "complete.json").read_text(encoding="utf-8")


class FakeProcessRunner:
    """Test double that writes a JSON export when the export command runs."""

    def __init__(
        self,
        *,
        payload: str | None = _COMPLETE_JSON,
        returncodes: list[int] | None = None,
        file_count: int = 1,
        error: Exception | None = None,
    ) -> None:
        self.payload = payload
        self.returncodes = returncodes or [0, 0]
        self.file_count = file_count
        self.error = error
        self.commands: list[list[str]] = []

    async def run(
        self,
        command: Sequence[str],
        *,
        cwd: Path,
        timeout_seconds: float,
    ) -> ProcessResult:
        self.commands.append(list(command))
        if self.error is not None:
            raise self.error
        returncode = self.returncodes.pop(0) if self.returncodes else 0
        if returncode == 0 and "export" in command:
            output_dir = Path(command[command.index("-output") + 1])
            output_dir.mkdir(parents=True, exist_ok=True)
            if self.payload is not None:
                for index in range(self.file_count):
                    name = "workspace.json" if index == 0 else f"other-{index}.json"
                    (output_dir / name).write_text(self.payload, encoding="utf-8")
        return ProcessResult(returncode=returncode, stdout="", stderr="")


@pytest.fixture(autouse=True)
def _fake_java(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "architecture_guardian.infrastructure.structurizr.loader.shutil.which",
        lambda _: "/fake/java",
    )


@pytest.fixture
def workspace_root(tmp_path: Path) -> Path:
    root = tmp_path / "architecture"
    root.mkdir()
    (root / "workspace.dsl").write_text("workspace {}", encoding="utf-8")
    return root


@pytest.fixture
def war(tmp_path: Path) -> Path:
    path = tmp_path / "structurizr.war"
    path.write_bytes(b"fake-war")
    return path


def _loader(
    workspace_root: Path,
    war: Path,
    runner: FakeProcessRunner,
    *,
    max_dsl_bytes: int = 1_000_000,
    max_export_json_bytes: int = 10_000_000,
    verify_war: bool = False,
) -> StructurizrArchitectureLoader:
    return StructurizrArchitectureLoader(
        war_path=war,
        war_sha256="0" * 64,
        allowed_root=workspace_root,
        java_executable="java",
        timeout_seconds=10,
        max_dsl_bytes=max_dsl_bytes,
        max_export_json_bytes=max_export_json_bytes,
        process_runner=runner,
        verify_war=verify_war,
    )


async def test_loads_and_maps_workspace(
    workspace_root: Path,
    war: Path,
) -> None:
    runner = FakeProcessRunner()
    loader = _loader(workspace_root, war, runner)

    loaded = await loader.load(WorkspaceSource("workspace.dsl"))

    assert loaded.workspace.name == "Gestion des Interventions"
    assert loaded.structurizr_version == STRUCTURIZR_VERSION
    assert len(loaded.workspace.model.elements) == 22
    assert len(runner.commands) == 2
    assert "validate" in runner.commands[0]
    assert "export" in runner.commands[1]
    assert "-format" in runner.commands[1]
    assert "json" in runner.commands[1]
    export_dir = Path(runner.commands[1][runner.commands[1].index("-output") + 1])
    assert not export_dir.exists()


async def test_absolute_path_is_rejected(
    workspace_root: Path,
    war: Path,
) -> None:
    loader = _loader(workspace_root, war, FakeProcessRunner())

    with pytest.raises(WorkspaceAccessError) as error:
        await loader.load(WorkspaceSource(str((workspace_root / "workspace.dsl").resolve())))

    assert error.value.code is LoadErrorCode.WORKSPACE_PATH_NOT_ALLOWED


async def test_path_traversal_is_rejected(
    tmp_path: Path,
    workspace_root: Path,
    war: Path,
) -> None:
    (tmp_path / "outside.dsl").write_text("workspace {}", encoding="utf-8")
    loader = _loader(workspace_root, war, FakeProcessRunner())

    with pytest.raises(WorkspaceAccessError) as error:
        await loader.load(WorkspaceSource("../outside.dsl"))

    assert error.value.code is LoadErrorCode.WORKSPACE_PATH_NOT_ALLOWED


async def test_extension_is_rejected(
    workspace_root: Path,
    war: Path,
) -> None:
    (workspace_root / "workspace.txt").write_text("workspace {}", encoding="utf-8")
    loader = _loader(workspace_root, war, FakeProcessRunner())

    with pytest.raises(WorkspaceAccessError) as error:
        await loader.load(WorkspaceSource("workspace.txt"))

    assert error.value.code is LoadErrorCode.WORKSPACE_EXTENSION_NOT_ALLOWED


async def test_missing_workspace_is_rejected(
    workspace_root: Path,
    war: Path,
) -> None:
    loader = _loader(workspace_root, war, FakeProcessRunner())

    with pytest.raises(WorkspaceAccessError) as error:
        await loader.load(WorkspaceSource("missing.dsl"))

    assert error.value.code is LoadErrorCode.WORKSPACE_NOT_FOUND


async def test_workspace_size_limit_is_enforced(
    workspace_root: Path,
    war: Path,
) -> None:
    (workspace_root / "workspace.dsl").write_text("x" * 100, encoding="utf-8")
    loader = _loader(workspace_root, war, FakeProcessRunner(), max_dsl_bytes=10)

    with pytest.raises(WorkspaceAccessError) as error:
        await loader.load(WorkspaceSource("workspace.dsl"))

    assert error.value.code is LoadErrorCode.WORKSPACE_TOO_LARGE


async def test_symlink_outside_root_is_rejected(
    tmp_path: Path,
    workspace_root: Path,
    war: Path,
) -> None:
    outside = tmp_path / "outside.dsl"
    outside.write_text("workspace {}", encoding="utf-8")
    link = workspace_root / "link.dsl"
    try:
        os.symlink(outside, link)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"Symlinks are not available: {exc}")
    loader = _loader(workspace_root, war, FakeProcessRunner())

    with pytest.raises(WorkspaceAccessError) as error:
        await loader.load(WorkspaceSource("link.dsl"))

    assert error.value.code is LoadErrorCode.WORKSPACE_PATH_NOT_ALLOWED


async def test_missing_war_is_rejected(
    tmp_path: Path,
    workspace_root: Path,
) -> None:
    loader = _loader(workspace_root, tmp_path / "missing.war", FakeProcessRunner())

    with pytest.raises(StructurizrToolError) as error:
        await loader.load(WorkspaceSource("workspace.dsl"))

    assert error.value.code is LoadErrorCode.STRUCTURIZR_WAR_NOT_FOUND


async def test_war_integrity_is_verified(
    workspace_root: Path,
    war: Path,
) -> None:
    loader = _loader(workspace_root, war, FakeProcessRunner(), verify_war=True)

    with pytest.raises(StructurizrToolError) as error:
        await loader.load(WorkspaceSource("workspace.dsl"))

    assert error.value.code is LoadErrorCode.STRUCTURIZR_WAR_INTEGRITY_FAILED


async def test_missing_java_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    workspace_root: Path,
    war: Path,
) -> None:
    monkeypatch.setattr(
        "architecture_guardian.infrastructure.structurizr.loader.shutil.which",
        lambda _: None,
    )
    loader = _loader(workspace_root, war, FakeProcessRunner())

    with pytest.raises(StructurizrToolError) as error:
        await loader.load(WorkspaceSource("workspace.dsl"))

    assert error.value.code is LoadErrorCode.JAVA_NOT_FOUND


async def test_validation_failure_is_reported(
    workspace_root: Path,
    war: Path,
) -> None:
    loader = _loader(
        workspace_root,
        war,
        FakeProcessRunner(returncodes=[1]),
    )

    with pytest.raises(StructurizrValidationError) as error:
        await loader.load(WorkspaceSource("workspace.dsl"))

    assert error.value.code is LoadErrorCode.DSL_VALIDATION_FAILED


async def test_export_failure_is_reported(
    workspace_root: Path,
    war: Path,
) -> None:
    loader = _loader(
        workspace_root,
        war,
        FakeProcessRunner(returncodes=[0, 1]),
    )

    with pytest.raises(StructurizrExportError) as error:
        await loader.load(WorkspaceSource("workspace.dsl"))

    assert error.value.code is LoadErrorCode.EXPORT_FAILED


async def test_missing_export_output_is_reported(
    workspace_root: Path,
    war: Path,
) -> None:
    loader = _loader(
        workspace_root,
        war,
        FakeProcessRunner(payload=None),
    )

    with pytest.raises(StructurizrExportError) as error:
        await loader.load(WorkspaceSource("workspace.dsl"))

    assert error.value.code is LoadErrorCode.EXPORT_OUTPUT_MISSING


async def test_ambiguous_export_output_is_reported(
    workspace_root: Path,
    war: Path,
) -> None:
    loader = _loader(
        workspace_root,
        war,
        FakeProcessRunner(file_count=2),
    )

    with pytest.raises(StructurizrExportError) as error:
        await loader.load(WorkspaceSource("workspace.dsl"))

    assert error.value.code is LoadErrorCode.EXPORT_OUTPUT_AMBIGUOUS


async def test_invalid_export_json_is_reported(
    workspace_root: Path,
    war: Path,
) -> None:
    loader = _loader(
        workspace_root,
        war,
        FakeProcessRunner(payload="{"),
    )

    with pytest.raises(JsonMappingError) as error:
        await loader.load(WorkspaceSource("workspace.dsl"))

    assert error.value.code is LoadErrorCode.JSON_INVALID


async def test_export_size_limit_is_enforced(
    workspace_root: Path,
    war: Path,
) -> None:
    loader = _loader(
        workspace_root,
        war,
        FakeProcessRunner(payload="x" * 100),
        max_export_json_bytes=10,
    )

    with pytest.raises(StructurizrExportError) as error:
        await loader.load(WorkspaceSource("workspace.dsl"))

    assert error.value.code is LoadErrorCode.EXPORT_TOO_LARGE


async def test_process_timeout_is_propagated(
    workspace_root: Path,
    war: Path,
) -> None:
    loader = _loader(
        workspace_root,
        war,
        FakeProcessRunner(
            error=StructurizrToolError(
                LoadErrorCode.STRUCTURIZR_TIMEOUT,
                "Timed out",
            )
        ),
    )

    with pytest.raises(StructurizrToolError) as error:
        await loader.load(WorkspaceSource("workspace.dsl"))

    assert error.value.code is LoadErrorCode.STRUCTURIZR_TIMEOUT
