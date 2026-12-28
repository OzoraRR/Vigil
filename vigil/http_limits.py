"""Bound request bytes before FastAPI decodes JSON, including streamed bodies."""

from fastapi import HTTPException
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

JSON_LIMIT = 256 * 1024
LEGACY_LIMIT = 16 * 1024 * 1024


class BodyLimit:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        from vigil.live import LIMIT

        path = scope["path"].rstrip("/")
        limit = {"/api/import": LEGACY_LIMIT, "/api/ml/imports": LIMIT}.get(
            path, JSON_LIMIT
        )
        lengths = Headers(scope=scope).getlist("content-length")
        if lengths:
            size = lengths[0]
            if (
                len(lengths) != 1
                or not size.isascii()
                or not size.isdecimal()
                or len(size) > 20
            ):
                return await JSONResponse({"detail": "Invalid request size."}, 400)(
                    scope, receive, send
                )
            if int(size) > limit:
                return await JSONResponse(
                    {"detail": "Request exceeds the size limit."}, 413
                )(scope, receive, send)
        remaining = limit

        async def bounded():
            nonlocal remaining
            message = await receive()
            remaining -= len(message.get("body", b""))
            if remaining < 0:
                raise HTTPException(413, "Request exceeds the size limit.")
            return message

        await self.app(scope, bounded, send)
