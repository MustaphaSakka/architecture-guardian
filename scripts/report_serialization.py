"""Compatibility shim for the demonstration scripts.

The serialization implementation now lives in the application reporting layer
so REST, CLI and scripts share exactly the same payload builders.
"""

from __future__ import annotations

from architecture_guardian.infrastructure.reporting.serialization import (
    analysis_report_payload,
    evaluation_report_payload,
)

__all__ = ["analysis_report_payload", "evaluation_report_payload"]
