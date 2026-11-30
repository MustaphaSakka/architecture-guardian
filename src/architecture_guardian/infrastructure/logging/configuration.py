"""Centralized standard-library logging configuration."""

from __future__ import annotations

import logging
import sys
from typing import TextIO

from architecture_guardian.infrastructure.logging.redaction import SensitiveDataFilter

_HANDLER_MARKER = "_architecture_guardian_handler"
_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"


def configure_logging(level: str = "INFO", stream: TextIO | None = None) -> None:
    """Configure root logging once and make repeated calls idempotent."""
    normalized_level = level.upper()
    root = logging.getLogger()
    root.setLevel(normalized_level)

    for handler in root.handlers:
        if getattr(handler, _HANDLER_MARKER, False):
            handler.setLevel(normalized_level)
            return

    handler = logging.StreamHandler(stream if stream is not None else sys.stderr)
    handler.setLevel(normalized_level)
    handler.setFormatter(logging.Formatter(_LOG_FORMAT))
    handler.addFilter(SensitiveDataFilter())
    setattr(handler, _HANDLER_MARKER, True)
    root.addHandler(handler)
