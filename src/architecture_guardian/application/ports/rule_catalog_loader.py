"""Port for loading and validating a YAML rule catalog."""

from __future__ import annotations

from typing import Protocol

from architecture_guardian.domain.rules.catalog import RuleCatalog


class RuleCatalogLoader(Protocol):
    """Load the externalized rule catalog."""

    def load(self) -> RuleCatalog:
        """Return a validated catalog."""
        ...
