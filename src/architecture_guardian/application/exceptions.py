"""Application-level errors for architecture loading and mapping."""

from __future__ import annotations

from enum import StrEnum

from architecture_guardian.domain.analysis import AnalysisErrorCode


class LoadErrorCode(StrEnum):
    """Stable error codes exposed by the loading use case."""

    WORKSPACE_NOT_FOUND = "WORKSPACE_NOT_FOUND"
    WORKSPACE_PATH_NOT_ALLOWED = "WORKSPACE_PATH_NOT_ALLOWED"
    WORKSPACE_EXTENSION_NOT_ALLOWED = "WORKSPACE_EXTENSION_NOT_ALLOWED"
    WORKSPACE_TOO_LARGE = "WORKSPACE_TOO_LARGE"
    STRUCTURIZR_WAR_NOT_FOUND = "STRUCTURIZR_WAR_NOT_FOUND"
    STRUCTURIZR_WAR_INTEGRITY_FAILED = "STRUCTURIZR_WAR_INTEGRITY_FAILED"
    JAVA_NOT_FOUND = "JAVA_NOT_FOUND"
    PROCESS_START_FAILED = "PROCESS_START_FAILED"
    STRUCTURIZR_TIMEOUT = "STRUCTURIZR_TIMEOUT"
    STRUCTURIZR_EXECUTION_FAILED = "STRUCTURIZR_EXECUTION_FAILED"
    DSL_VALIDATION_FAILED = "DSL_VALIDATION_FAILED"
    EXPORT_FAILED = "EXPORT_FAILED"
    EXPORT_OUTPUT_MISSING = "EXPORT_OUTPUT_MISSING"
    EXPORT_OUTPUT_AMBIGUOUS = "EXPORT_OUTPUT_AMBIGUOUS"
    EXPORT_TOO_LARGE = "EXPORT_TOO_LARGE"
    PROCESS_OUTPUT_TOO_LARGE = "PROCESS_OUTPUT_TOO_LARGE"
    JSON_INVALID = "JSON_INVALID"
    JSON_STRUCTURE_INVALID = "JSON_STRUCTURE_INVALID"
    MODEL_INVARIANT_VIOLATION = "MODEL_INVARIANT_VIOLATION"


class ArchitectureLoadError(Exception):
    """Base class for architecture loading failures."""

    def __init__(self, code: LoadErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class WorkspaceAccessError(ArchitectureLoadError):
    """The workspace path is missing, forbidden, or too large."""


class StructurizrToolError(ArchitectureLoadError):
    """The Structurizr tool, Java, or external process failed."""


class StructurizrValidationError(ArchitectureLoadError):
    """Structurizr rejected the DSL."""


class StructurizrExportError(ArchitectureLoadError):
    """Structurizr could not produce a usable JSON export."""


class JsonMappingError(ArchitectureLoadError):
    """The exported JSON is invalid or structurally incompatible."""


class ModelInvariantError(ArchitectureLoadError):
    """The mapped data violates the internal model invariants."""


class RuleCatalogErrorCode(StrEnum):
    """Stable error codes for rule catalog loading."""

    RULE_CATALOG_NOT_FOUND = "RULE_CATALOG_NOT_FOUND"
    RULE_CATALOG_INVALID = "RULE_CATALOG_INVALID"
    YAML_INVALID = "YAML_INVALID"
    DUPLICATE_RULE_ID = "DUPLICATE_RULE_ID"
    UNKNOWN_RULE_TYPE = "UNKNOWN_RULE_TYPE"
    INVALID_RULE_PARAMETERS = "INVALID_RULE_PARAMETERS"
    INVALID_QUALITY_GATE = "INVALID_QUALITY_GATE"
    EMPTY_RULE_CATALOG = "EMPTY_RULE_CATALOG"
    NO_ENABLED_RULES = "NO_ENABLED_RULES"


class RuleCatalogError(Exception):
    """The YAML rule catalog cannot be loaded or validated."""

    def __init__(self, code: RuleCatalogErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class ArchitectureAnalysisError(Exception):
    """A controlled failure of the optional qualitative analysis.

    Messages are safe to display: they never contain API keys, request headers,
    raw prompts or raw provider responses.
    """

    def __init__(self, code: AnalysisErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
