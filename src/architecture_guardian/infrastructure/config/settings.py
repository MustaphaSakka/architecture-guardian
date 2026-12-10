"""Application settings loaded from environment variables and an optional .env file."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any, ClassVar, Literal
from urllib.parse import urlparse

from pydantic import AliasChoices, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from architecture_guardian.infrastructure.structurizr.version import (
    STRUCTURIZR_WAR_FILENAME,
    STRUCTURIZR_WAR_SHA256,
)

Environment = Literal["development", "test", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
AiProvider = Literal["opencode_go", "mock", "disabled"]
AiResponseFormat = Literal["none", "json_object"]


def _package_version() -> str:
    """Return the installed package version, with a safe fallback for uninstalled sources."""
    try:
        return version("architecture-guardian")
    except PackageNotFoundError:
        return "0.0.0"


class Settings(BaseSettings):
    """Centralized, validated application configuration."""

    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_prefix="GUARDIAN_",
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="architecture-guardian", min_length=1)
    app_version: str = Field(default_factory=_package_version, min_length=1)
    environment: Environment = "development"
    log_level: LogLevel = "INFO"
    host: str = Field(default="127.0.0.1", min_length=1)
    port: int = Field(default=8000, ge=1, le=65535)

    workspace_root: Path = Field(default=Path("architecture"))
    rules_dir: Path = Field(default=Path("rules"))
    structurizr_war_path: Path = Field(
        default_factory=lambda: Path("tools") / "structurizr" / STRUCTURIZR_WAR_FILENAME
    )
    structurizr_war_sha256: str = Field(
        default=STRUCTURIZR_WAR_SHA256,
        min_length=64,
        max_length=64,
        pattern=r"^[A-Fa-f0-9]{64}$",
    )
    structurizr_java_executable: str = Field(default="java", min_length=1)
    structurizr_timeout_seconds: float = Field(default=60.0, gt=0)
    max_dsl_bytes: int = Field(default=1_000_000, gt=0)
    max_export_json_bytes: int = Field(default=10_000_000, gt=0)
    max_request_body_bytes: int = Field(default=16_384, gt=0)

    ai_enabled: bool = False
    ai_provider: AiProvider = "opencode_go"
    ai_model: str = Field(default="deepseek-v4.1-flash", min_length=1)
    ai_base_url: str = Field(default="https://opencode.ai/zen/go/v1", min_length=1)
    ai_timeout_seconds: float = Field(default=300.0, gt=0)
    ai_max_output_tokens: int = Field(default=16_000, gt=0)
    ai_max_input_chars: int = Field(default=60_000, gt=0)
    ai_include_descriptions: bool = True
    ai_include_properties: bool = True
    ai_max_description_chars: int = Field(default=2_000, gt=0)
    ai_max_property_value_chars: int = Field(default=500, gt=0)
    ai_max_properties_per_element: int = Field(default=50, gt=0)
    ai_response_format: AiResponseFormat = "none"
    ai_prompt_version: str = Field(default="m4-v1", min_length=1)
    ai_capture_raw_response: bool = False
    ai_raw_response_max_bytes: int = Field(default=65_536, gt=0)
    ai_raw_response_dir: Path = Field(default=Path("reports") / "diagnostics")
    opencode_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("OPENCODE_API_KEY", "GUARDIAN_OPENCODE_API_KEY"),
    )

    langfuse_enabled: bool = False
    langfuse_public_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("LANGFUSE_PUBLIC_KEY", "GUARDIAN_LANGFUSE_PUBLIC_KEY"),
    )
    langfuse_secret_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("LANGFUSE_SECRET_KEY", "GUARDIAN_LANGFUSE_SECRET_KEY"),
    )
    langfuse_base_url: str = Field(
        default="https://cloud.langfuse.com",
        min_length=1,
        validation_alias=AliasChoices(
            "LANGFUSE_BASE_URL",
            "LANGFUSE_HOST",
            "GUARDIAN_LANGFUSE_BASE_URL",
        ),
    )

    eval_dataset_name: str = Field(
        default="architecture-guardian-evaluation-v1",
        min_length=1,
    )
    eval_max_concurrency: int = Field(default=1, ge=1, le=20)
    eval_include_relationship_descriptions: bool = True
    eval_judge_model: str | None = None
    eval_judge_prompt_version: str = Field(default="judge-v1", min_length=1)
    eval_judge_max_output_tokens: int = Field(default=1024, gt=0)

    @field_validator("app_name", "host", mode="before")
    @classmethod
    def _strip_required_text(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("environment", mode="before")
    @classmethod
    def _normalize_environment(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("ai_provider", "ai_response_format", mode="before")
    @classmethod
    def _normalize_ai_choice(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator(
        "ai_model",
        "ai_base_url",
        "ai_prompt_version",
        "langfuse_base_url",
        "eval_dataset_name",
        "eval_judge_prompt_version",
        mode="before",
    )
    @classmethod
    def _strip_ai_text(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("eval_judge_model", mode="before")
    @classmethod
    def _normalize_judge_model(cls, value: Any) -> Any:
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value

    @field_validator("ai_base_url")
    @classmethod
    def _validate_ai_base_url(cls, value: str) -> str:
        normalized = value.rstrip("/")
        parsed = urlparse(normalized)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("ai_base_url must be an absolute HTTP(S) URL")
        return normalized

    @field_validator("langfuse_base_url")
    @classmethod
    def _validate_langfuse_base_url(cls, value: str) -> str:
        normalized = value.rstrip("/")
        parsed = urlparse(normalized)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("langfuse_base_url must be an absolute HTTP(S) URL")
        return normalized
