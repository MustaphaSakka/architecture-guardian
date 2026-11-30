"""Narrow JSON-over-HTTP transport used by the OpenCode Go adapter."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

import httpx2


@dataclass(frozen=True, slots=True)
class HttpResponse:
    """Minimal HTTP response, without headers or request metadata."""

    status_code: int
    body: str


class JsonHttpTransport(Protocol):
    """Transport contract that keeps provider tests network-free."""

    async def post(
        self,
        url: str,
        *,
        headers: Mapping[str, str],
        payload: Mapping[str, object],
        timeout_seconds: float,
    ) -> HttpResponse:
        """POST one JSON payload and return the response body."""
        ...


class HttpxJsonTransport:
    """Async httpx2 transport with no retries and no shell access."""

    async def post(
        self,
        url: str,
        *,
        headers: Mapping[str, str],
        payload: Mapping[str, object],
        timeout_seconds: float,
    ) -> HttpResponse:
        timeout = httpx2.Timeout(timeout_seconds)
        async with httpx2.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                url,
                headers=dict(headers),
                json=dict(payload),
            )
            return HttpResponse(status_code=response.status_code, body=response.text)
