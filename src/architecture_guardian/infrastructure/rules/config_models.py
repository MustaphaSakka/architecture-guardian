"""Strict Pydantic models for the YAML rule catalog."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from architecture_guardian.domain.rules.enums import RuleCategory, Severity

_RULE_ID_PATTERN = r"^[A-Z][A-Z0-9]*-[0-9]{3}$"
_SEMVER_PATTERN = r"^\d+\.\d+\.\d+$"


class RuleConfigModel(BaseModel):
    """One rule as declared in YAML."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=_RULE_ID_PATTERN)
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    version: str = Field(pattern=_SEMVER_PATTERN)
    owner: str = Field(min_length=1)
    created_at: date
    updated_at: date
    standard: str = Field(min_length=1)
    category: RuleCategory
    rule_type: str = Field(min_length=1)
    severity: Severity
    enabled: bool
    parameters: dict[str, Any] = Field(default_factory=dict)
    recommendation: str = Field(min_length=1)

    @model_validator(mode="after")
    def _validate_dates(self) -> RuleConfigModel:
        if self.updated_at < self.created_at:
            raise ValueError("updated_at must not precede created_at")
        return self


class RuleFileModel(BaseModel):
    """One YAML rule file."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    version: Literal["1"]
    rules: list[RuleConfigModel] = Field(min_length=1)


class QualityGateConfigModel(BaseModel):
    """YAML quality gate policy."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    version: Literal["1"]
    blocking_severities: list[Severity] = Field(default_factory=lambda: [Severity.CRITICAL])
    fail_on_inconclusive: bool = False
