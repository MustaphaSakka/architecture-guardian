"""Reporting-specific application errors."""

from __future__ import annotations


class ReportError(Exception):
    """Base class for controlled reporting failures."""


class UnsupportedReportFormatError(ReportError):
    """No renderer is registered for the requested format."""
