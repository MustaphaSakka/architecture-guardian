"""Composition root for optional Langfuse observability."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from architecture_guardian.application.ports.observability import Observability
from architecture_guardian.application.services.null_observability import NullObservability
from architecture_guardian.infrastructure.config import Settings

logger = logging.getLogger(__name__)

ClientFactory = Callable[[Settings], Any]


def _create_langfuse_client(settings: Settings) -> Any:
    from langfuse import Langfuse

    from architecture_guardian.infrastructure.observability.masking import (
        mask_otel_spans,
    )

    public_key = settings.langfuse_public_key
    secret_key = settings.langfuse_secret_key
    if public_key is None or secret_key is None:
        raise ValueError("Langfuse credentials are missing")
    return Langfuse(
        public_key=public_key.get_secret_value(),
        secret_key=secret_key.get_secret_value(),
        base_url=settings.langfuse_base_url,
        environment=settings.environment,
        release=settings.app_version,
        debug=False,
        mask_otel_spans=mask_otel_spans,
    )


def create_observability(
    settings: Settings,
    *,
    client_factory: ClientFactory | None = None,
) -> Observability:
    """Create one observability instance, or a no-op when disabled or misconfigured."""
    if not settings.langfuse_enabled:
        return NullObservability()

    public_key = settings.langfuse_public_key
    secret_key = settings.langfuse_secret_key
    if (
        public_key is None
        or secret_key is None
        or not public_key.get_secret_value().strip()
        or not secret_key.get_secret_value().strip()
    ):
        logger.warning("Langfuse tracing disabled: public or secret key is missing.")
        return NullObservability()

    try:
        client = (client_factory or _create_langfuse_client)(settings)
        from architecture_guardian.infrastructure.observability import (
            LangfuseObservability,
        )
    except Exception as error:
        logger.warning(
            "Langfuse tracing disabled: client initialization failed (%s).",
            type(error).__name__,
        )
        return NullObservability()

    logger.info("Langfuse tracing initialized (environment=%s).", settings.environment)
    return LangfuseObservability(client)
