"""Serves the built website from the same address as the API, and adds security headers to every reply."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from starlette.datastructures import MutableHeaders

from backend.app.core.errors import ApiError

HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",  # YouTube needs the site's address to play a lecture.
    "Permissions-Policy": "camera=(), geolocation=(), microphone=(self)",
}


class SecurityHeaders:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        async def add(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in HEADERS.items():
                    headers.setdefault(name, value)
            await send(message)

        await self.app(scope, receive, add if scope["type"] == "http" else send)


def serve_website(app: FastAPI, folder: Path) -> None:
    """Files as they are, and index.html for every page address, because the website does its own routing."""
    root = folder.resolve()
    index = root / "index.html"
    if not index.is_file():
        raise RuntimeError(f"WEBSITE_DIR has no index.html: {root}. Run “npm run build” in frontend first.")

    @app.get("/{path:path}", include_in_schema=False)
    def website(path: str) -> FileResponse:
        if path == "api" or path.startswith("api/"):
            raise ApiError(404, "not_found", "This address does not exist.")
        file = (root / path).resolve()
        if path and file.is_relative_to(root) and file.is_file():
            # Names in assets/ change with their content, so browsers can keep them.
            return FileResponse(file, headers={"Cache-Control": "public, max-age=31536000, immutable" if path.startswith("assets/") else "no-cache"})
        if path.startswith("assets/"):
            raise ApiError(404, "not_found", "This file does not exist.")
        return FileResponse(index, headers={"Cache-Control": "no-cache"})
