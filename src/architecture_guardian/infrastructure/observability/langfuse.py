"""Langfuse implementation of the observability port.

The adapter is the only module that imports the Langfuse SDK. Every SDK call is
isolated so that a tracing failure never changes a business result.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from typing import Any

from langfuse import propagate_attributes

from architecture_guardian.application.ports.observability import (
    Observation,
    ObservationKind,
    ObservationLevel,
)
from architecture_guardian.application.services.null_observability import NullObservation
from architecture_guardian.infrastructure.logging.redaction import redact_sensitive_data

logger = logging.getLogger(__name__)

_MAX_METADATA_VALUE_CHARS = 200
_MAX_PAYLOAD_VALUE_CHARS = 2_000
_MAX_SEQUENCE_ITEMS = 50
_MAX_SEQUENCE_ITEM_CHARS = 500

# Strict allowlist: unknown metadata keys are dropped before reaching the SDK.
_ALLOWED_ATTRIBUTES = frozenset(
    {
        "analysis_status",
        "blocking_rule_count",
        "content_characters",
        "context_characters",
        "context_truncated",
        "context_warning_count",
        "diagnostic_count",
        "disabled_rule_count",
        "duration_ms",
        "element_count",
        "error_code",
        "error_type",
        "finish_reason",
        "global_status",
        "grounded_recommendation_count",
        "grounded_risk_count",
        "grounding_warning_count",
        "hypothesis_count",
        "input_tokens",
        "interface",
        "max_output_tokens",
        "missing_information_count",
        "model",
        "observation_count",
        "omitted_elements",
        "omitted_relationships",
        "omitted_rules",
        "operation",
        "output_tokens",
        "overall_assessment",
        "prompt_version",
        "provider",
        "quality_gate_status",
        "reasoning_tokens",
        "recommendation_count",
        "relationship_count",
        "response_format",
        "risk_confidence_avg",
        "risk_confidence_max",
        "risk_confidence_min",
        "risk_count",
        "rules_errors",
        "rules_evaluated",
        "rules_failed",
        "rules_inconclusive",
        "rules_not_applicable",
        "rules_passed",
        "status",
        "structurizr_version",
        "tool",
        "total_recommendation_count",
        "total_risk_count",
        "total_tokens",
        "trace_id",
        "view_count",
        "workspace_id",
    }
)

_SENSITIVE_KEY_MARKERS = (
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


def _is_sensitive_key(key: str) -> bool:
    lowered = key.lower()
    return any(marker in lowered for marker in _SENSITIVE_KEY_MARKERS)


def _sanitize_text(value: str, max_chars: int) -> str:
    return redact_sensitive_data(value)[:max_chars]


def _sanitize_metadata(
    metadata: Mapping[str, object] | None,
) -> dict[str, object] | None:
    if not metadata:
        return None
    cleaned: dict[str, object] = {}
    for key, value in metadata.items():
        if key not in _ALLOWED_ATTRIBUTES or _is_sensitive_key(key) or value is None:
            continue
        if isinstance(value, str):
            cleaned[key] = _sanitize_text(value, _MAX_METADATA_VALUE_CHARS)
        elif isinstance(value, (bool, int, float)):
            cleaned[key] = value
    return cleaned or None


def _sanitize_payload(value: object) -> object:
    if isinstance(value, str):
        return _sanitize_text(value, _MAX_PAYLOAD_VALUE_CHARS)
    if isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, Mapping):
        cleaned_mapping: dict[str, object] = {}
        for key, item in value.items():
            if not isinstance(key, str) or key not in _ALLOWED_ATTRIBUTES:
                continue
            if _is_sensitive_key(key) or item is None:
                continue
            cleaned_mapping[key] = _sanitize_payload(item)
        return cleaned_mapping
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return [
            _sanitize_text(item, _MAX_SEQUENCE_ITEM_CHARS)
            for item in value[:_MAX_SEQUENCE_ITEMS]
            if isinstance(item, str)
        ]
    return None


def _safe_exit(manager: Any, error: BaseException | None) -> None:
    try:
        if error is None:
            manager.__exit__(None, None, None)
        else:
            manager.__exit__(type(error), error, error.__traceback__)
    except Exception as exit_error:
        logger.warning("Langfuse observation exit failed (%s).", type(exit_error).__name__)


class LangfuseObservation:
    """Observation wrapper that never lets an SDK error escape."""

    def __init__(self, handle: Any) -> None:
        self._handle = handle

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
            payload["output"] = _sanitize_payload(output)
        if metadata is not None:
            sanitized_metadata = _sanitize_metadata(metadata)
            if sanitized_metadata is not None:
                payload["metadata"] = sanitized_metadata
        if model is not None:
            payload["model"] = model
        if usage_details is not None:
            payload["usage_details"] = dict(usage_details)
        if level is not None:
            payload["level"] = level
        if status_message is not None:
            payload["status_message"] = _sanitize_text(
                status_message,
                _MAX_METADATA_VALUE_CHARS,
            )
        if not payload:
            return
        try:
            self._handle.update(**payload)
        except Exception as error:
            logger.warning("Langfuse observation update failed (%s).", type(error).__name__)

    def record_error(self, code: str, *, error_type: str | None = None) -> None:
        metadata: dict[str, object] = {"error_code": _sanitize_text(code, 100)}
        if error_type is not None:
            metadata["error_type"] = _sanitize_text(error_type, 100)
        self.update(
            metadata=metadata,
            level="ERROR",
            status_message=_sanitize_text(code, 100),
        )


class LangfuseObservability:
    """Langfuse-backed observability with defensive error handling."""

    def __init__(
        self,
        client: Any,
        *,
        attributes_factory: Callable[..., AbstractContextManager[Any]] | None = None,
    ) -> None:
        self._client = client
        self._attributes_factory = (
            attributes_factory if attributes_factory is not None else (propagate_attributes)
        )
        self._closed = False

    @contextmanager
    def attributes(
        self,
        *,
        trace_name: str | None = None,
        metadata: Mapping[str, object] | None = None,
        tags: Sequence[str] = (),
    ) -> Iterator[None]:
        manager: Any | None = None
        try:
            manager = self._attributes_factory(
                trace_name=trace_name,
                metadata=_sanitize_metadata(metadata),
                tags=list(tags) if tags else None,
                as_baggage=False,
            )
            manager.__enter__()
        except Exception as error:
            logger.warning("Langfuse attributes could not start (%s).", type(error).__name__)
            yield
            return
        try:
            yield
        except BaseException as error:
            _safe_exit(manager, error)
            raise
        else:
            _safe_exit(manager, None)

    @contextmanager
    def observation(
        self,
        name: str,
        *,
        kind: ObservationKind = "span",
        input: object | None = None,
        metadata: Mapping[str, object] | None = None,
        model: str | None = None,
        version: str | None = None,
    ) -> Iterator[Observation]:
        manager: Any | None = None
        try:
            manager = self._client.start_as_current_observation(
                name=name,
                as_type=kind,
                input=_sanitize_payload(input) if input is not None else None,
                metadata=_sanitize_metadata(metadata),
                model=model,
                version=version,
            )
            handle = manager.__enter__()
        except Exception as error:
            logger.warning(
                "Langfuse observation %s could not start (%s).",
                name,
                type(error).__name__,
            )
            yield NullObservation()
            return
        try:
            yield LangfuseObservation(handle)
        except BaseException as error:
            _safe_exit(manager, error)
            raise
        else:
            _safe_exit(manager, None)

    def current_trace_id(self) -> str | None:
        try:
            trace_id = self._client.get_current_trace_id()
        except Exception as error:
            logger.warning("Langfuse trace id lookup failed (%s).", type(error).__name__)
            return None
        return trace_id if isinstance(trace_id, str) else None

    def flush(self) -> None:
        if self._closed:
            return
        try:
            self._client.flush()
        except Exception as error:
            logger.warning("Langfuse flush failed (%s).", type(error).__name__)

    def shutdown(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self._client.shutdown()
        except Exception as error:
            logger.warning("Langfuse shutdown failed (%s).", type(error).__name__)
