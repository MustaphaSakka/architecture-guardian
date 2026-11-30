"""Shared pytest fixtures."""

from __future__ import annotations

import logging
from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from architecture_guardian.application.dto import ApplicationInfo
from architecture_guardian.interfaces.rest import create_rest_app


@pytest.fixture(autouse=True)
def _reset_guardian_logging() -> Iterator[None]:
    """Remove the application handler after each test and restore the root level."""
    root = logging.getLogger()
    original_level = root.level
    yield
    for handler in list(root.handlers):
        if getattr(handler, "_architecture_guardian_handler", False):
            root.removeHandler(handler)
    root.setLevel(original_level)


@pytest.fixture
def application_info() -> ApplicationInfo:
    """Stable application identity used by interface tests."""
    return ApplicationInfo(
        name="architecture-guardian",
        version="0.1.0",
        environment="test",
    )


@pytest.fixture
def app(application_info: ApplicationInfo) -> FastAPI:
    """REST application assembled with the test identity."""
    return create_rest_app(application_info)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    """HTTP client bound to the test application."""
    with TestClient(app) as test_client:
        yield test_client
