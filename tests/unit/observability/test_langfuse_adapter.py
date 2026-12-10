"""Network-free tests for the Langfuse observability adapter."""

from __future__ import annotations

import pytest

from architecture_guardian.infrastructure.observability.langfuse import (
    LangfuseObservability,
)
from tests.unit.observability.helpers import FakeAttributesFactory, FakeClient


def test_observation_forwards_safe_fields() -> None:
    client = FakeClient()
    observability = LangfuseObservability(client)

    with observability.observation(
        "architecture.evaluate",
        kind="span",
        input={"workspace_id": "w1", "password": "hidden"},
        metadata={"rules_evaluated": 3, "unknown_key": "dropped"},
    ) as observation:
        observation.update(
            output={"global_status": "PASS"},
            metadata={"rules_passed": 2, "authorization": "hidden"},
            model="deepseek-v4.1-flash",
            usage_details={"input_tokens": 10, "output_tokens": 5},
            level="DEFAULT",
            status_message="ok",
        )

    assert client.start_calls[0]["name"] == "architecture.evaluate"
    assert client.start_calls[0]["as_type"] == "span"
    assert client.start_calls[0]["input"] == {"workspace_id": "w1"}
    assert client.start_calls[0]["metadata"] == {"rules_evaluated": 3}
    assert client.managers[0].exited == [(None, None, None)]
    assert client.managers[0].observation.updates == [
        {
            "output": {"global_status": "PASS"},
            "metadata": {"rules_passed": 2},
            "model": "deepseek-v4.1-flash",
            "usage_details": {"input_tokens": 10, "output_tokens": 5},
            "level": "DEFAULT",
            "status_message": "ok",
        }
    ]


def test_record_error_uses_stable_code() -> None:
    client = FakeClient()
    observability = LangfuseObservability(client)

    with observability.observation("architecture.analyze") as observation:
        observation.record_error("AI_TIMEOUT", error_type="TimeoutException")

    update = client.managers[0].observation.updates[-1]
    assert update["level"] == "ERROR"
    assert update["status_message"] == "AI_TIMEOUT"
    assert update["metadata"] == {
        "error_code": "AI_TIMEOUT",
        "error_type": "TimeoutException",
    }


def test_start_failure_does_not_break_business_code() -> None:
    client = FakeClient(fail_start=True)
    observability = LangfuseObservability(client)

    with observability.observation("architecture.evaluate") as observation:
        observation.update(metadata={"rules_evaluated": 1})
        result = "business-result"

    assert result == "business-result"


def test_update_failure_does_not_break_business_code() -> None:
    client = FakeClient(fail_update=True)
    observability = LangfuseObservability(client)

    with observability.observation("architecture.evaluate") as observation:
        observation.update(metadata={"rules_evaluated": 1})
        result = "business-result"

    assert result == "business-result"


def test_exit_failure_does_not_break_business_code() -> None:
    client = FakeClient(fail_exit=True)
    observability = LangfuseObservability(client)

    with observability.observation("architecture.evaluate"):
        result = "business-result"

    assert result == "business-result"


def test_business_exception_is_propagated_even_if_exit_fails() -> None:
    client = FakeClient(fail_exit=True)
    observability = LangfuseObservability(client)

    with (
        pytest.raises(ValueError, match="business"),
        observability.observation("architecture.evaluate"),
    ):
        raise ValueError("business failure")


def test_attributes_are_forwarded_without_baggage() -> None:
    factory = FakeAttributesFactory()
    observability = LangfuseObservability(FakeClient(), attributes_factory=factory)

    with observability.attributes(
        trace_name="architecture.evaluate",
        metadata={"interface": "mcp", "unknown_key": "dropped"},
        tags=("mcp", "m3"),
    ):
        pass

    assert factory.calls == [
        {
            "trace_name": "architecture.evaluate",
            "metadata": {"interface": "mcp"},
            "tags": ["mcp", "m3"],
            "as_baggage": False,
        }
    ]
    assert factory.exited == 1


def test_attributes_failure_does_not_break_business_code() -> None:
    factory = FakeAttributesFactory(fail_enter=True)
    observability = LangfuseObservability(FakeClient(), attributes_factory=factory)

    with observability.attributes(trace_name="architecture.evaluate"):
        result = "business-result"

    assert result == "business-result"


def test_current_trace_id_and_failures() -> None:
    assert LangfuseObservability(FakeClient(trace_id="trace-1")).current_trace_id() == "trace-1"
    assert LangfuseObservability(FakeClient(fail_trace_id=True)).current_trace_id() is None
    assert LangfuseObservability(FakeClient(trace_id=None)).current_trace_id() is None


def test_flush_and_shutdown_are_isolated() -> None:
    client = FakeClient(fail_flush=True, fail_shutdown=True)
    observability = LangfuseObservability(client)

    observability.flush()
    observability.shutdown()

    assert client.flush_calls == 1
    assert client.shutdown_calls == 1


def test_flush_and_shutdown_are_idempotent() -> None:
    client = FakeClient()
    observability = LangfuseObservability(client)

    observability.flush()
    observability.shutdown()
    observability.shutdown()
    observability.flush()

    assert client.flush_calls == 1
    assert client.shutdown_calls == 1


def test_unsupported_metadata_values_are_dropped() -> None:
    client = FakeClient()
    observability = LangfuseObservability(client)

    with observability.observation(
        "architecture.evaluate",
        metadata={"rules_evaluated": 3, "model": object()},
    ):
        pass

    assert client.start_calls[0]["metadata"] == {"rules_evaluated": 3}
