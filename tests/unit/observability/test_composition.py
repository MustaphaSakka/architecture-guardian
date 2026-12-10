"""Composition-root injection tests for observability."""

from __future__ import annotations

from architecture_guardian.application.services import NullObservability
from architecture_guardian.bootstrap.app import create_application
from architecture_guardian.infrastructure.config import Settings


def test_rest_composition_injects_null_observability_by_default() -> None:
    settings = Settings(_env_file=None, langfuse_enabled=False)

    app = create_application(settings)

    assert isinstance(app.state.services.observability, NullObservability)
