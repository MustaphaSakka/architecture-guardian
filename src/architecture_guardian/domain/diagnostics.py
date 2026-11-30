"""Structured diagnostics produced while mapping external architecture data."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class DiagnosticSeverity(StrEnum):
    """Severity of a mapping diagnostic."""

    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class DiagnosticCode(StrEnum):
    """Stable diagnostic codes."""

    MISSING_ARCHITECTURE_ID = "MISSING_ARCHITECTURE_ID"
    EMPTY_ARCHITECTURE_ID = "EMPTY_ARCHITECTURE_ID"
    MISSING_TECHNOLOGY = "MISSING_TECHNOLOGY"
    MISSING_DESCRIPTION = "MISSING_DESCRIPTION"
    UNSUPPORTED_VIEW_COLLECTION = "UNSUPPORTED_VIEW_COLLECTION"
    UNSUPPORTED_ELEMENT_COLLECTION = "UNSUPPORTED_ELEMENT_COLLECTION"
    UNSUPPORTED_FIELD = "UNSUPPORTED_FIELD"
    UNMAPPED_DOCUMENTATION = "UNMAPPED_DOCUMENTATION"
    UNMAPPED_CONFIGURATION = "UNMAPPED_CONFIGURATION"


@dataclass(frozen=True, slots=True)
class Diagnostic:
    """A non-fatal observation about external data that was not fully mapped."""

    code: DiagnosticCode
    severity: DiagnosticSeverity
    message: str
    path: str
