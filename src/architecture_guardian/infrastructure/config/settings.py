"""Application settings loaded from environment variables and an optional .env file."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any, ClassVar, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from architecture_guardian.infrastructure.structurizr.version import (
    STRUCTURIZR_WAR_FILENAME,
    STRUCTURIZR_WAR_SHA256,
)

Environment = Literal["development", "test", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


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
