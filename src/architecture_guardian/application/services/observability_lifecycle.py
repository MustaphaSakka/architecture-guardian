"""Shared, failure-isolated shutdown sequence for observability implementations."""

from __future__ import annotations

import logging
from collections.abc import Callable

from architecture_guardian.application.ports import Observability

logger = logging.getLogger(__name__)


def shutdown_observability(observability: Observability) -> None:
    """Flush then shut down observability, isolating each failure."""
    _run_isolated("flush", observability.flush)
    _run_isolated("shutdown", observability.shutdown)


def _run_isolated(action_name: str, action: Callable[[], None]) -> None:
    try:
        action()
    except Exception as error:
        logger.warning(
            "Observability %s failed (%s).",
            action_name,
            type(error).__name__,
        )
