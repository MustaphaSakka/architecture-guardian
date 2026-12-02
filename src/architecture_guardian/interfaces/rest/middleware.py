"""ASGI middleware limiting architecture request bodies."""

from __future__ import annotations

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from architecture_guardian.interfaces.rest.errors import problem_response

_ARCHITECTURE_PREFIX = "/api/v1/architectures"


class BodySizeLimitMiddleware:
    """Reject oversized architecture requests before the router handles them."""

    def __init__(self, app: ASGIApp, *, max_body_bytes: int) -> None:
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope.get("path", "").startswith(_ARCHITECTURE_PREFIX):
            await self.app(scope, receive, send)
            return

        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                continue
            body.extend(message.get("body", b""))
            if len(body) > self.max_body_bytes:
                response = problem_response(
                    status_code=413,
                    title="Content Too Large",
                    detail="The request body is too large.",
                    instance=scope.get("path", ""),
                    code="REQUEST_TOO_LARGE",
                )
                await response(scope, receive, send)
                return
            if not message.get("more_body", False):
                break

        replayed: Message = {
            "type": "http.request",
            "body": bytes(body),
            "more_body": False,
        }

        async def replay() -> Message:
            return replayed

        await self.app(scope, replay, send)
