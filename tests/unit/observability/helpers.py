"""Shared fakes for observability unit tests."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field

from architecture_guardian.application.ports import ObservationLevel
from architecture_guardian.application.services import NullObservability


class FakeObservation:
    def __init__(self) -> None:
        self.updates: list[dict[str, object]] = []

    def update(self, **kwargs: object) -> None:
        self.updates.append(dict(kwargs))


class FakeManager:
    def __init__(self, observation: FakeObservation, *, fail_exit: bool = False) -> None:
        self.observation = observation
        self.fail_exit = fail_exit
        self.entered = 0
        self.exited: list[tuple[object, object, object]] = []

    def __enter__(self) -> FakeObservation:
        self.entered += 1
        return self.observation

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.exited.append((exc_type, exc, traceback))
        if self.fail_exit:
            raise RuntimeError("exit failed")


class FakeClient:
    def __init__(
        self,
        *,
        fail_start: bool = False,
        fail_update: bool = False,
        fail_exit: bool = False,
        trace_id: str | None = "trace-1",
        fail_trace_id: bool = False,
        fail_flush: bool = False,
        fail_shutdown: bool = False,
    ) -> None:
        self.fail_start = fail_start
        self.fail_update = fail_update
        self.fail_exit = fail_exit
        self.trace_id = trace_id
        self.fail_trace_id = fail_trace_id
        self.fail_flush = fail_flush
        self.fail_shutdown = fail_shutdown
        self.start_calls: list[dict[str, object]] = []
        self.flush_calls = 0
        self.shutdown_calls = 0
        self.managers: list[FakeManager] = []

    def start_as_current_observation(self, **kwargs: object) -> FakeManager:
        self.start_calls.append(dict(kwargs))
        if self.fail_start:
            raise RuntimeError("start failed")
        manager = FakeManager(FakeObservation(), fail_exit=self.fail_exit)
        if self.fail_update:
            manager.observation.update = _raise_update  # type: ignore[method-assign]
        self.managers.append(manager)
        return manager

    def get_current_trace_id(self) -> str | None:
        if self.fail_trace_id:
            raise RuntimeError("trace id failed")
        return self.trace_id

    def flush(self) -> None:
        self.flush_calls += 1
        if self.fail_flush:
            raise RuntimeError("flush failed")

    def shutdown(self) -> None:
        self.shutdown_calls += 1
        if self.fail_shutdown:
            raise RuntimeError("shutdown failed")


def _raise_update(**kwargs: object) -> None:
    raise RuntimeError("update failed")


class FakeAttributesFactory:
    def __init__(self, *, fail_enter: bool = False, fail_exit: bool = False) -> None:
        self.fail_enter = fail_enter
        self.fail_exit = fail_exit
        self.calls: list[dict[str, object]] = []
        self.exited = 0

    @contextmanager
    def __call__(
        self,
        **kwargs: object,
    ) -> Iterator[None]:
        self.calls.append(dict(kwargs))
        if self.fail_enter:
            raise RuntimeError("attributes failed")
        try:
            yield
        finally:
            self.exited += 1
            if self.fail_exit:
                raise RuntimeError("attributes exit failed")


def metadata_keys(metadata: Mapping[str, object] | None) -> set[str]:
    return set(metadata or {})


@dataclass
class RecordedObservation:
    name: str
    kind: str
    input: object | None
    metadata: Mapping[str, object] | None
    parent: str | None
    updates: list[dict[str, object]] = field(default_factory=list)
    errors: list[tuple[str, str | None]] = field(default_factory=list)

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
        payload: dict[str, object] = {}
        if output is not None:
            payload["output"] = output
        if metadata is not None:
            payload["metadata"] = dict(metadata)
        if model is not None:
            payload["model"] = model
        if usage_details is not None:
            payload["usage_details"] = dict(usage_details)
        if level is not None:
            payload["level"] = level
        if status_message is not None:
            payload["status_message"] = status_message
        self.updates.append(payload)

    def record_error(self, code: str, *, error_type: str | None = None) -> None:
        self.errors.append((code, error_type))


class RecordingObservability:
    """In-memory observability that records nested observations."""

    def __init__(self) -> None:
        self.observations: list[RecordedObservation] = []
        self.attribute_calls: list[dict[str, object]] = []
        self._stack: list[RecordedObservation] = []

    @contextmanager
    def observation(
        self,
        name: str,
        *,
        kind: str = "span",
        input: object | None = None,
        metadata: Mapping[str, object] | None = None,
        model: str | None = None,
        version: str | None = None,
    ) -> Iterator[RecordedObservation]:
        recorded = RecordedObservation(
            name=name,
            kind=kind,
            input=input,
            metadata=dict(metadata) if metadata is not None else None,
            parent=self._stack[-1].name if self._stack else None,
        )
        self.observations.append(recorded)
        self._stack.append(recorded)
        try:
            yield recorded
        finally:
            self._stack.pop()

    @contextmanager
    def attributes(
        self,
        *,
        trace_name: str | None = None,
        metadata: Mapping[str, object] | None = None,
        tags: Sequence[str] = (),
    ) -> Iterator[None]:
        self.attribute_calls.append(
            {
                "trace_name": trace_name,
                "metadata": dict(metadata) if metadata is not None else None,
                "tags": list(tags),
            }
        )
        yield

    def current_trace_id(self) -> str | None:
        return "trace-test" if self._stack else None

    def flush(self) -> None:
        return None

    def shutdown(self) -> None:
        return None


class RecordingLifecycleObservability(NullObservability):
    """No-op observability that records lifecycle calls and can fail them."""

    def __init__(self, *, fail_flush: bool = False, fail_shutdown: bool = False) -> None:
        self.fail_flush = fail_flush
        self.fail_shutdown = fail_shutdown
        self.flush_calls = 0
        self.shutdown_calls = 0
        self.calls: list[str] = []

    def flush(self) -> None:
        self.flush_calls += 1
        self.calls.append("flush")
        if self.fail_flush:
            raise RuntimeError("flush failed")

    def shutdown(self) -> None:
        self.shutdown_calls += 1
        self.calls.append("shutdown")
        if self.fail_shutdown:
            raise RuntimeError("shutdown failed")


def metadata_of(observation: RecordedObservation) -> dict[str, object]:
    metadata: dict[str, object] = {}
    if observation.metadata is not None:
        metadata.update(observation.metadata)
    for update in observation.updates:
        update_metadata = update.get("metadata")
        if isinstance(update_metadata, Mapping):
            metadata.update(update_metadata)
    return metadata
