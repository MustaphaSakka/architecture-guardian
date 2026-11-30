"""REST response schemas for the health endpoint."""

from __future__ import annotations

from typing import ClassVar, Literal

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    """Minimal application health response."""

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    status: Literal["ok"] = Field(default="ok", description="Application status.")
    application: str = Field(min_length=1, description="Application name.")
    version: str = Field(min_length=1, description="Application version.")
    environment: str = Field(min_length=1, description="Runtime environment.")
