"""MCP lifecycle tests for observability shutdown."""

from __future__ import annotations

import pytest

from architecture_guardian.bootstrap import mcp as bootstrap_mcp
from architecture_guardian.infrastructure.config import Settings
from tests.unit.observability.helpers import RecordingLifecycleObservability


class FakeServer:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.transports: list[str] = []

    def run(self, transport: str) -> None:
        self.transports.append(transport)
        if self.fail:
            raise RuntimeError("server failed")


def test_mcp_main_flushes_and_shuts_down(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observability = RecordingLifecycleObservability()
    server = FakeServer()
    calls: list[RecordingLifecycleObservability] = []

    def factory(settings: Settings) -> RecordingLifecycleObservability:
        calls.append(observability)
        return observability

    monkeypatch.setattr(bootstrap_mcp, "create_observability", factory)
    monkeypatch.setattr(
        bootstrap_mcp,
        "create_mcp_server",
        lambda settings, *, observability: server,
    )

    bootstrap_mcp.main()

    assert len(calls) == 1
    assert server.transports == ["stdio"]
    assert observability.calls == ["flush", "shutdown"]


def test_mcp_main_cleans_up_when_server_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observability = RecordingLifecycleObservability()
    server = FakeServer(fail=True)

    monkeypatch.setattr(
        bootstrap_mcp,
        "create_observability",
        lambda settings: observability,
    )
    monkeypatch.setattr(
        bootstrap_mcp,
        "create_mcp_server",
        lambda settings, *, observability: server,
    )

    with pytest.raises(RuntimeError, match="server failed"):
        bootstrap_mcp.main()

    assert observability.calls == ["flush", "shutdown"]


def test_mcp_reuses_injected_observability(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observability = RecordingLifecycleObservability()

    def fail_factory(settings: Settings) -> RecordingLifecycleObservability:
        raise AssertionError("create_observability must not be called")

    monkeypatch.setattr(bootstrap_mcp, "create_observability", fail_factory)

    server = bootstrap_mcp.create_mcp_server(
        Settings(_env_file=None, langfuse_enabled=False),
        observability=observability,
    )

    assert server is not None
