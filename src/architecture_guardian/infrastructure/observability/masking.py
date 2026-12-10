"""Deterministic masking applied to Langfuse span attributes before export."""

from __future__ import annotations

from langfuse.types import (
    MaskOtelSpansParams,
    MaskOtelSpansResult,
    OtelSpanIdentifier,
    OtelSpanPatch,
)

from architecture_guardian.infrastructure.logging.redaction import redact_sensitive_data

_SENSITIVE_ATTRIBUTE_MARKERS = (
    "password",
    "passwd",
    "secret",
    "token",
    "api_key",
    "apikey",
    "credential",
    "authorization",
    "connection_string",
    "private_key",
)
_CONTENT_ATTRIBUTE_PREFIX = "gen_ai."


def _is_sensitive_attribute(key: str) -> bool:
    lowered = key.lower()
    return any(marker in lowered for marker in _SENSITIVE_ATTRIBUTE_MARKERS)


def _is_content_attribute(key: str) -> bool:
    lowered = key.lower()
    return lowered.startswith(_CONTENT_ATTRIBUTE_PREFIX) and lowered.endswith(".content")


def mask_otel_spans(
    *,
    params: MaskOtelSpansParams,
) -> MaskOtelSpansResult | None:
    """Remove sensitive attributes and redact credential patterns in span strings."""
    patches: dict[OtelSpanIdentifier, OtelSpanPatch] = {}
    for identifier, span in params.spans.items():
        deleted: list[str] = []
        replacements: dict[str, str] = {}

        for key, value in span.attributes.items():
            if _is_sensitive_attribute(key) or _is_content_attribute(key):
                deleted.append(key)
                continue
            if isinstance(value, str):
                redacted = redact_sensitive_data(value)
                if redacted != value:
                    replacements[key] = redacted

        if deleted or replacements:
            patches[identifier] = OtelSpanPatch(
                delete_attributes=tuple(deleted),
                set_attributes=replacements,
            )

    if not patches:
        return None
    return MaskOtelSpansResult(span_patches=patches)
