"""REST request schemas for architecture operations."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

WorkspacePath = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=500),
]


class _RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class WorkspaceRequest(_RequestModel):
    """A logical workspace path relative to the configured architecture root."""

    workspace_path: WorkspacePath = Field(
        description="Path relative to GUARDIAN_WORKSPACE_ROOT, with a .dsl extension.",
    )


class AnalyzeRequest(WorkspaceRequest):
    """A workspace request with optional per-call AI control."""

    enable_ai: bool | None = Field(
        default=None,
        description=(
            "false disables M4 for this call; true cannot enable AI when the global "
            "configuration disables it; null uses the global configuration."
        ),
    )
