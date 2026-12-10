"""Unit tests for Langfuse span masking."""

from __future__ import annotations

from langfuse.types import MaskOtelSpansParams, OtelSpanData, OtelSpanIdentifier

from architecture_guardian.infrastructure.observability.masking import mask_otel_spans


def _span(span_id: str, attributes: dict[str, object]) -> OtelSpanData:
    return OtelSpanData(
        trace_id="trace-1",
        span_id=span_id,
        parent_span_id=None,
        name="observation",
        instrumentation_scope_name="test",
        instrumentation_scope_version=None,
        attributes=attributes,  # type: ignore[arg-type]
        resource_attributes={},
    )


def test_mask_deletes_sensitive_and_content_attributes() -> None:
    params = MaskOtelSpansParams(
        spans={
            OtelSpanIdentifier(trace_id="trace-1", span_id="span-1"): _span(
                "span-1",
                {
                    "langfuse.observation.metadata.authorization": "Bearer abc",
                    "gen_ai.prompt.0.content": "secret prompt",
                    "langfuse.observation.metadata.rules_failed": 2,
                },
            )
        }
    )

    result = mask_otel_spans(params=params)

    assert result is not None
    patch = result.span_patches[OtelSpanIdentifier(trace_id="trace-1", span_id="span-1")]
    assert patch is not None
    assert set(patch.delete_attributes) == {
        "langfuse.observation.metadata.authorization",
        "gen_ai.prompt.0.content",
    }
    assert patch.set_attributes == {}


def test_mask_redacts_credentials_in_regular_strings() -> None:
    params = MaskOtelSpansParams(
        spans={
            OtelSpanIdentifier(trace_id="trace-1", span_id="span-1"): _span(
                "span-1",
                {"custom.note": "Authorization: Bearer abcdefgh12345678"},
            )
        }
    )

    result = mask_otel_spans(params=params)

    assert result is not None
    patch = result.span_patches[OtelSpanIdentifier(trace_id="trace-1", span_id="span-1")]
    assert patch is not None
    masked_value = patch.set_attributes["custom.note"]
    assert isinstance(masked_value, str)
    assert "abcdefgh12345678" not in masked_value
    assert "[REDACTED]" in masked_value


def test_mask_returns_none_when_nothing_changes() -> None:
    params = MaskOtelSpansParams(
        spans={
            OtelSpanIdentifier(trace_id="trace-1", span_id="span-1"): _span(
                "span-1",
                {"langfuse.observation.metadata.rules_failed": 2},
            )
        }
    )

    assert mask_otel_spans(params=params) is None
