"""Application DTOs shared with interface adapters."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ApplicationInfo:
    """Identity of the running application, exposed by the health endpoint."""

    name: str
    version: str
    environment: str
