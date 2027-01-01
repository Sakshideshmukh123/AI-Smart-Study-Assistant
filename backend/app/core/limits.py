"""Stops oversized requests before they are read into memory or onto disk."""

from starlette.exceptions import HTTPException

from backend.app.core.errors import error_response

MESSAGE = "The request is larger than the allowed upload size."


class BodySizeLimit:
    """ASGI middleware. It runs before FastAPI reads the upload or checks the sign-in."""

    def __init__(self, app, max_bytes: int):
        self.app, self.max_bytes = app, max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        declared = dict(scope["headers"]).get(b"content-length", b"0")
        if declared.isdigit() and int(declared) > self.max_bytes:
            return await error_response(413, "too_large", MESSAGE)(scope, receive, send)

        received = 0

        async def limited_receive():
            # Requests can leave out Content-Length, so the real size is counted too.
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > self.max_bytes:
                raise HTTPException(413, MESSAGE)
            return message

        await self.app(scope, limited_receive, send)
