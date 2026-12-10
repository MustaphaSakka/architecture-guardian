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
    "GUARDIAN_AI_ENABLED",
    "GUARDIAN_AI_PROVIDER",
    "GUARDIAN_AI_MODEL",
    "GUARDIAN_AI_BASE_URL",
    "GUARDIAN_AI_TIMEOUT_SECONDS",
    "GUARDIAN_AI_MAX_OUTPUT_TOKENS",
    "GUARDIAN_AI_MAX_INPUT_CHARS",
    "GUARDIAN_AI_INCLUDE_DESCRIPTIONS",
    "GUARDIAN_AI_INCLUDE_PROPERTIES",
    "GUARDIAN_AI_RESPONSE_FORMAT",
    "GUARDIAN_AI_PROMPT_VERSION",
    "GUARDIAN_AI_MAX_DESCRIPTION_CHARS",
    "GUARDIAN_AI_MAX_PROPERTY_VALUE_CHARS",
    "GUARDIAN_AI_MAX_PROPERTIES_PER_ELEMENT",
    "GUARDIAN_AI_CAPTURE_RAW_RESPONSE",
    "GUARDIAN_AI_RAW_RESPONSE_MAX_BYTES",
    "GUARDIAN_AI_RAW_RESPONSE_DIR",
    "OPENCODE_API_KEY",
    "GUARDIAN_OPENCODE_API_KEY",
    "GUARDIAN_LANGFUSE_ENABLED",
    "LANGFUSE_PUBLIC_KEY",
    "LANGFUSE_SECRET_KEY",
    "LANGFUSE_BASE_URL",
    "LANGFUSE_HOST",
    "GUARDIAN_LANGFUSE_PUBLIC_KEY",
    "GUARDIAN_LANGFUSE_SECRET_KEY",
    "GUARDIAN_LANGFUSE_BASE_URL",
    "GUARDIAN_EVAL_DATASET_NAME",
    "GUARDIAN_EVAL_MAX_CONCURRENCY",
    "GUARDIAN_EVAL_INCLUDE_RELATIONSHIP_DESCRIPTIONS",
    "GUARDIAN_EVAL_JUDGE_MODEL",
    "GUARDIAN_EVAL_JUDGE_PROMPT_VERSION",
    "GUARDIAN_EVAL_JUDGE_MAX_OUTPUT_TOKENS",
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
    assert settings.ai_enabled is False
    assert settings.ai_provider == "opencode_go"
    assert settings.ai_model == "deepseek-v4.1-flash"
    assert settings.ai_base_url == "https://opencode.ai/zen/go/v1"
    assert settings.ai_timeout_seconds == 300.0
    assert settings.ai_max_output_tokens == 16_000
    assert settings.ai_max_input_chars == 60_000
    assert settings.ai_include_descriptions is True
    assert settings.ai_include_properties is True
    assert settings.ai_response_format == "none"
    assert settings.ai_prompt_version == "m4-v1"
    assert settings.ai_max_description_chars == 2_000
    assert settings.ai_max_property_value_chars == 500
    assert settings.ai_max_properties_per_element == 50
    assert settings.ai_capture_raw_response is False
    assert settings.ai_raw_response_max_bytes == 65_536
    assert settings.ai_raw_response_dir == Path("reports") / "diagnostics"
    assert settings.opencode_api_key is None
    assert settings.langfuse_enabled is False
    assert settings.langfuse_public_key is None
    assert settings.langfuse_secret_key is None
    assert settings.langfuse_base_url == "https://cloud.langfuse.com"
    assert settings.eval_dataset_name == "architecture-guardian-evaluation-v1"
    assert settings.eval_max_concurrency == 1
    assert settings.eval_include_relationship_descriptions is True
    assert settings.eval_judge_model is None
    assert settings.eval_judge_prompt_version == "judge-v1"
    assert settings.eval_judge_max_output_tokens == 1024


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


def test_ai_settings_can_be_overridden(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_guardian_environment(monkeypatch)
    monkeypatch.setenv("GUARDIAN_AI_ENABLED", "true")
    monkeypatch.setenv("GUARDIAN_AI_PROVIDER", "MOCK")
    monkeypatch.setenv("GUARDIAN_AI_MODEL", "  custom-model  ")
    monkeypatch.setenv("GUARDIAN_AI_BASE_URL", "https://example.test/v1/")
    monkeypatch.setenv("GUARDIAN_AI_TIMEOUT_SECONDS", "30")
    monkeypatch.setenv("GUARDIAN_AI_MAX_OUTPUT_TOKENS", "1234")
    monkeypatch.setenv("GUARDIAN_AI_MAX_INPUT_CHARS", "4321")
    monkeypatch.setenv("GUARDIAN_AI_INCLUDE_DESCRIPTIONS", "false")
    monkeypatch.setenv("GUARDIAN_AI_INCLUDE_PROPERTIES", "false")
    monkeypatch.setenv("GUARDIAN_AI_RESPONSE_FORMAT", "JSON_OBJECT")
    monkeypatch.setenv("GUARDIAN_AI_PROMPT_VERSION", "test-v1")

    settings = Settings()

    assert settings.ai_enabled is True
    assert settings.ai_provider == "mock"
    assert settings.ai_model == "custom-model"
    assert settings.ai_base_url == "https://example.test/v1"
    assert settings.ai_timeout_seconds == 30.0
    assert settings.ai_max_output_tokens == 1234
    assert settings.ai_max_input_chars == 4321
    assert settings.ai_include_descriptions is False
    assert settings.ai_include_properties is False
    assert settings.ai_response_format == "json_object"
    assert settings.ai_prompt_version == "test-v1"


def test_raw_response_capture_settings_can_be_overridden(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_guardian_environment(monkeypatch)
    monkeypatch.setenv("GUARDIAN_AI_CAPTURE_RAW_RESPONSE", "true")
    monkeypatch.setenv("GUARDIAN_AI_RAW_RESPONSE_MAX_BYTES", "2048")
    monkeypatch.setenv("GUARDIAN_AI_RAW_RESPONSE_DIR", "reports/custom")

    settings = Settings()

    assert settings.ai_capture_raw_response is True
    assert settings.ai_raw_response_max_bytes == 2048
    assert settings.ai_raw_response_dir == Path("reports/custom")


def test_opencode_api_key_is_read_from_unprefixed_environment(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_guardian_environment(monkeypatch)
    monkeypatch.setenv("OPENCODE_API_KEY", "unprefixed-secret")

    settings = Settings()

    assert settings.opencode_api_key is not None
    assert settings.opencode_api_key.get_secret_value() == "unprefixed-secret"
    assert "unprefixed-secret" not in repr(settings)


def test_opencode_api_key_prefixed_alias_is_supported(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_guardian_environment(monkeypatch)
    monkeypatch.setenv("GUARDIAN_OPENCODE_API_KEY", "prefixed-secret")

    settings = Settings()

    assert settings.opencode_api_key is not None
    assert settings.opencode_api_key.get_secret_value() == "prefixed-secret"


def test_invalid_ai_provider_is_rejected() -> None:
    with pytest.raises(ValidationError, match="ai_provider"):
        Settings.model_validate({"ai_provider": "unknown"})


def test_invalid_ai_response_format_is_rejected() -> None:
    with pytest.raises(ValidationError, match="ai_response_format"):
        Settings.model_validate({"ai_response_format": "json_schema"})


def test_invalid_ai_base_url_is_rejected() -> None:
    with pytest.raises(ValidationError, match="ai_base_url"):
        Settings.model_validate({"ai_base_url": "opencode.ai/v1"})
    with pytest.raises(ValidationError, match="ai_base_url"):
        Settings.model_validate({"ai_base_url": "https://"})


def test_blank_ai_model_is_rejected() -> None:
    with pytest.raises(ValidationError, match="ai_model"):
        Settings.model_validate({"ai_model": "   "})


def test_langfuse_settings_are_disabled_by_default(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_guardian_environment(monkeypatch)

    settings = Settings()

    assert settings.langfuse_enabled is False
    assert settings.langfuse_public_key is None
    assert settings.langfuse_secret_key is None
    assert settings.langfuse_base_url == "https://cloud.langfuse.com"


def test_langfuse_settings_are_read_from_unprefixed_environment(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_guardian_environment(monkeypatch)
    monkeypatch.setenv("GUARDIAN_LANGFUSE_ENABLED", "true")
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-test")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-test")
    monkeypatch.setenv("LANGFUSE_BASE_URL", "https://cloud.langfuse.com/")

    settings = Settings()

    assert settings.langfuse_enabled is True
    assert settings.langfuse_public_key is not None
    assert settings.langfuse_public_key.get_secret_value() == "pk-lf-test"
    assert settings.langfuse_secret_key is not None
    assert settings.langfuse_secret_key.get_secret_value() == "sk-lf-test"
    assert settings.langfuse_base_url == "https://cloud.langfuse.com"
    assert "sk-lf-test" not in repr(settings)


def test_evaluation_settings_can_be_overridden(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_guardian_environment(monkeypatch)
    monkeypatch.setenv("GUARDIAN_EVAL_DATASET_NAME", "  custom-dataset  ")
    monkeypatch.setenv("GUARDIAN_EVAL_MAX_CONCURRENCY", "3")
    monkeypatch.setenv("GUARDIAN_EVAL_INCLUDE_RELATIONSHIP_DESCRIPTIONS", "false")
    monkeypatch.setenv("GUARDIAN_EVAL_JUDGE_MODEL", "  judge-model  ")
    monkeypatch.setenv("GUARDIAN_EVAL_JUDGE_PROMPT_VERSION", "judge-v2")
    monkeypatch.setenv("GUARDIAN_EVAL_JUDGE_MAX_OUTPUT_TOKENS", "512")

    settings = Settings()

    assert settings.eval_dataset_name == "custom-dataset"
    assert settings.eval_max_concurrency == 3
    assert settings.eval_include_relationship_descriptions is False
    assert settings.eval_judge_model == "judge-model"
    assert settings.eval_judge_prompt_version == "judge-v2"
    assert settings.eval_judge_max_output_tokens == 512


def test_blank_judge_model_is_normalized_to_none() -> None:
    assert Settings.model_validate({"eval_judge_model": "   "}).eval_judge_model is None


def test_langfuse_prefixed_aliases_are_supported(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_guardian_environment(monkeypatch)
    monkeypatch.setenv("GUARDIAN_LANGFUSE_PUBLIC_KEY", "pk-lf-prefixed")
    monkeypatch.setenv("GUARDIAN_LANGFUSE_SECRET_KEY", "sk-lf-prefixed")
    monkeypatch.setenv("GUARDIAN_LANGFUSE_BASE_URL", "https://langfuse.example.test")

    settings = Settings()

    assert settings.langfuse_public_key is not None
    assert settings.langfuse_public_key.get_secret_value() == "pk-lf-prefixed"
    assert settings.langfuse_secret_key is not None
    assert settings.langfuse_secret_key.get_secret_value() == "sk-lf-prefixed"
    assert settings.langfuse_base_url == "https://langfuse.example.test"


def test_langfuse_host_alias_is_supported(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_guardian_environment(monkeypatch)
    monkeypatch.setenv("LANGFUSE_HOST", "https://langfuse.example.test/")

    settings = Settings()

    assert settings.langfuse_base_url == "https://langfuse.example.test"


def test_invalid_langfuse_base_url_is_rejected() -> None:
    with pytest.raises(ValidationError, match="langfuse_base_url"):
        Settings.model_validate({"langfuse_base_url": "cloud.langfuse.com"})
    with pytest.raises(ValidationError, match="langfuse_base_url"):
        Settings.model_validate({"langfuse_base_url": "https://"})
