"""Domain-level exceptions."""

from __future__ import annotations


class DomainError(Exception):
    """Base class for domain errors."""


class DomainValidationError(DomainError):
    """Raised when a domain object or aggregate violates an invariant."""
