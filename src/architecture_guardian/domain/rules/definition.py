"""Rule definition model."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date

from architecture_guardian.domain.exceptions import DomainValidationError
from architecture_guardian.domain.rules.enums import RuleCategory, Severity

_RULE_ID_PATTERN = re.compile(r"^[A-Z][A-Z0-9]*-[0-9]{3}$")
_SEMVER_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")


@dataclass(frozen=True, slots=True)
class RuleDefinition:
    """Externalized metadata and parameters of a rule."""

    id: str
    name: str
    description: str
    version: str
    owner: str
    created_at: date
    updated_at: date
    standard: str
    category: RuleCategory
    rule_type: str
    severity: Severity
    enabled: bool
    parameters: Mapping[str, object]
    recommendation: str

    def __post_init__(self) -> None:
        for field_name in (
            "id",
            "name",
            "description",
            "version",
            "owner",
            "standard",
            "rule_type",
            "recommendation",
        ):
            if not str(getattr(self, field_name)).strip():
                raise DomainValidationError(f"Rule {field_name} must not be empty")
        if not _RULE_ID_PATTERN.fullmatch(self.id):
            raise DomainValidationError("Rule id must match an identifier such as SEC-001")
        if not _SEMVER_PATTERN.fullmatch(self.version):
            raise DomainValidationError("Rule version must use semantic versioning")
        if self.updated_at < self.created_at:
            raise DomainValidationError("Rule updated_at must not precede created_at")
        for key in self.parameters:
            if not isinstance(key, str) or not key.strip():
                raise DomainValidationError("Rule parameter keys must not be empty")
