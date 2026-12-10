"""Provider-neutral observability port.

The port deliberately exposes only the small surface needed by the application:
trace-level attributes, nested observations, a current trace identifier and an
explicit shutdown. It contains no Langfuse, OpenTelemetry or framework import.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager
from typing import Literal, Protocol

ObservationKind = Literal["span", "generation", "tool", "chain", "agent", "retriever"]
ObservationLevel = Literal["DEBUG", "DEFAULT", "WARNING", "ERROR"]


class Observation(Protocol):
    """A single trace observation with a controlled update surface."""

    def update(
        self,
        *,
        output: object | None = None,
        metadata: Mapping[str, object] | None = None,
        model: str | None = None,
        usage_details: Mapping[str, int] | None = None,
        level: ObservationLevel | None = None,
        status_message: str | None = None,
    ) -> None:
        """Update the observation with safe, already-bounded values."""
        ...

    def record_error(self, code: str, *, error_type: str | None = None) -> None:
        """Mark the observation as failed using a stable, non-sensitive code."""
        ...


class Observability(Protocol):
    """Trace and observation lifecycle for one application process."""

    def attributes(
        self,
        *,
        trace_name: str | None = None,
        metadata: Mapping[str, object] | None = None,
        tags: Sequence[str] = (),
    ) -> AbstractContextManager[None]:
        """Propagate trace-level attributes to observations created in the context."""
        ...

    def observation(
        self,
        name: str,
        *,
        kind: ObservationKind = "span",
        input: object | None = None,
        metadata: Mapping[str, object] | None = None,
        model: str | None = None,
        version: str | None = None,
    ) -> AbstractContextManager[Observation]:
        """Create a nested observation that becomes the active context."""
        ...

    def current_trace_id(self) -> str | None:
        """Return the active trace identifier when tracing is active."""
        ...

    def flush(self) -> None:
        """Flush buffered observations without failing the caller."""
        ...

    def shutdown(self) -> None:
        """Flush and release tracing resources without failing the caller."""
        ...
