"""Unit tests for centralized configuration."""

from __future__ import annotations

from importlib.metadata import version
from pathlib import Path

import pytest
from pydantic import ValidationError

from architecture_guardian.infrastructure.config import Settings

_GUARDIAN_ENV_VARS = (
    "GUARDIAN_APP_NAME",
    "GUARDIAN_APP_VERSION",
    "GUARDIAN_ENVIRONMENT",
    "GUARDIAN_LOG_LEVEL",
    "GUARDIAN_HOST",
    "GUARDIAN_PORT",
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
