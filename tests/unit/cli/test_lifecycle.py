"""CLI lifecycle tests for observability shutdown."""

from __future__ import annotations

from collections.abc import Sequence

import pytest

from architecture_guardian.bootstrap import cli as bootstrap_cli
from architecture_guardian.interfaces.cli.services import CLIServices
from tests.unit.observability.helpers import RecordingLifecycleObservability


def test_cli_main_flushes_and_shuts_down(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observability = RecordingLifecycleObservability()
    calls: list[RecordingLifecycleObservability] = []

    def factory(settings: object) -> RecordingLifecycleObservability:
        calls.append(observability)
        return observability

    def run_cli(
        services: CLIServices,
        argv: Sequence[str] | None = None,
        *,
        version: str = "0.0.0",
    ) -> int:
        return 0

    monkeypatch.setattr(bootstrap_cli, "create_observability", factory)
    monkeypatch.setattr(bootstrap_cli, "run_cli", run_cli)

    assert bootstrap_cli.main([]) == 0
    assert len(calls) == 1
    assert observability.calls == ["flush", "shutdown"]


def test_cli_main_cleans_up_when_command_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observability = RecordingLifecycleObservability()
    monkeypatch.setattr(
        bootstrap_cli,
        "create_observability",
        lambda settings: observability,
    )

    def run_cli(
        services: CLIServices,
        argv: Sequence[str] | None = None,
        *,
        version: str = "0.0.0",
    ) -> int:
        raise RuntimeError("command failed")

    monkeypatch.setattr(bootstrap_cli, "run_cli", run_cli)

    with pytest.raises(RuntimeError, match="command failed"):
        bootstrap_cli.main([])

    assert observability.calls == ["flush", "shutdown"]
