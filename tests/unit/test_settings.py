"""Unit tests for centralized configuration."""

from __future__ import annotations

from importlib.metadata import version
from pathlib import Path

import pytest
from pydantic import ValidationError

from architecture_guardian.infrastructure.config import Settings
from architecture_guardian.infrastructure.structurizr.version import (
    STRUCTURIZR_WAR_FILENAME,
    STRUCTURIZR_WAR_SHA256,
)

_GUARDIAN_ENV_VARS = (
    "GUARDIAN_APP_NAME",
    "GUARDIAN_APP_VERSION",
    "GUARDIAN_ENVIRONMENT",
    "GUARDIAN_LOG_LEVEL",
    "GUARDIAN_HOST",
    "GUARDIAN_PORT",
    "GUARDIAN_WORKSPACE_ROOT",
    "GUARDIAN_RULES_DIR",
    "GUARDIAN_STRUCTURIZR_WAR_PATH",
    "GUARDIAN_STRUCTURIZR_WAR_SHA256",
    "GUARDIAN_STRUCTURIZR_JAVA_EXECUTABLE",
    "GUARDIAN_STRUCTURIZR_TIMEOUT_SECONDS",
    "GUARDIAN_MAX_DSL_BYTES",
    "GUARDIAN_MAX_EXPORT_JSON_BYTES",
)


def _clear_guardian_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for variable in _GUARDIAN_ENV_VARS:
        monkeypatch.delenv(variable, raising=False)


def test_settings_defaults(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_guardian_environment(monkeypatch)

    settings = Settings()

    assert settings.app_name == "architecture-guardian"
    assert settings.app_version == version("architecture-guardian")
    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert settings.host == "127.0.0.1"
    assert settings.port == 8000
    assert settings.workspace_root == Path("architecture")
    assert settings.rules_dir == Path("rules")
    assert settings.structurizr_war_path == (
        Path("tools") / "structurizr" / STRUCTURIZR_WAR_FILENAME
    )
    assert settings.structurizr_war_sha256 == STRUCTURIZR_WAR_SHA256
    assert settings.structurizr_java_executable == "java"
    assert settings.structurizr_timeout_seconds == 60.0
    assert settings.max_dsl_bytes == 1_000_000
    assert settings.max_export_json_bytes == 10_000_000


def test_environment_variables_override_defaults(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_guardian_environment(monkeypatch)
    monkeypatch.setenv("GUARDIAN_APP_NAME", "  custom-app  ")
    monkeypatch.setenv("GUARDIAN_APP_VERSION", "2.3.4")
    monkeypatch.setenv("GUARDIAN_ENVIRONMENT", "TEST")
    monkeypatch.setenv("GUARDIAN_LOG_LEVEL", "debug")
    monkeypatch.setenv("GUARDIAN_HOST", "192.0.2.10")
    monkeypatch.setenv("GUARDIAN_PORT", "9001")

    settings = Settings()

    assert settings.app_name == "custom-app"
    assert settings.app_version == "2.3.4"
    assert settings.environment == "test"
    assert settings.log_level == "DEBUG"
    assert settings.host == "192.0.2.10"
    assert settings.port == 9001


def test_dotenv_file_is_loaded(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_guardian_environment(monkeypatch)
    (tmp_path / ".env").write_text(
        "GUARDIAN_APP_NAME=dotenv-app\nGUARDIAN_LOG_LEVEL=warning\n",
        encoding="utf-8",
    )

    settings = Settings()

    assert settings.app_name == "dotenv-app"
    assert settings.log_level == "WARNING"


def test_invalid_port_is_rejected() -> None:
    with pytest.raises(ValidationError, match="port"):
        Settings.model_validate({"port": 70000})


def test_invalid_log_level_is_rejected() -> None:
    with pytest.raises(ValidationError, match="log_level"):
        Settings.model_validate({"log_level": "VERBOSE"})


def test_blank_application_name_is_rejected() -> None:
    with pytest.raises(ValidationError, match="app_name"):
        Settings.model_validate({"app_name": "   "})


def test_invalid_structurizr_timeout_is_rejected() -> None:
    with pytest.raises(ValidationError, match="structurizr_timeout_seconds"):
        Settings.model_validate({"structurizr_timeout_seconds": 0})


def test_invalid_war_sha256_is_rejected() -> None:
    with pytest.raises(ValidationError, match="structurizr_war_sha256"):
        Settings.model_validate({"structurizr_war_sha256": "not-a-sha256"})
