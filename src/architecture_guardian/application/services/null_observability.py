"""No-op observability implementation used when tracing is disabled."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from contextlib import AbstractContextManager, nullcontext

from architecture_guardian.application.ports.observability import (
    Observation,
    ObservationLevel,
)


class NullObservation:
    """Observation that discards every update."""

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
        return None

    def record_error(self, code: str, *, error_type: str | None = None) -> None:
        return None


class NullObservability:
    """Observability implementation that performs no I/O."""

    def attributes(
        self,
        *,
        trace_name: str | None = None,
        metadata: Mapping[str, object] | None = None,
        tags: Sequence[str] = (),
    ) -> AbstractContextManager[None]:
        return nullcontext()

    def observation(
        self,
        name: str,
        *,
        kind: str = "span",
        input: object | None = None,
        metadata: Mapping[str, object] | None = None,
        model: str | None = None,
        version: str | None = None,
    ) -> AbstractContextManager[Observation]:
        return nullcontext(NullObservation())

    def current_trace_id(self) -> str | None:
        return None

    def flush(self) -> None:
        return None

    def shutdown(self) -> None:
        return None
