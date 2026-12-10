"""Unit tests for the no-op observability implementation."""

from __future__ import annotations

from architecture_guardian.application.services import NullObservability


def test_null_observability_is_inert() -> None:
    observability = NullObservability()

    with (
        observability.attributes(
            trace_name="architecture.evaluate",
            metadata={"interface": "test"},
            tags=("test",),
        ),
        observability.observation(
            "architecture.evaluate",
            kind="span",
            input={"workspace_id": "w1"},
            metadata={"rules_evaluated": 1},
        ) as observation,
    ):
        observation.update(output={"global_status": "PASS"})
        observation.record_error("AI_TIMEOUT")

    assert observability.current_trace_id() is None
    observability.flush()
    observability.shutdown()
