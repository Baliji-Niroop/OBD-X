"""Serve the built React app from the API process."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from starlette.exceptions import HTTPException
from starlette.responses import FileResponse, Response
from starlette.staticfiles import StaticFiles
from starlette.types import Receive, Scope, Send

API_PREFIXES = ("api/", "ws/")


class SPAStaticFiles(StaticFiles):
    """Static files that fall back to index.html for client-side routes."""

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await send({"type": "websocket.close", "code": 1008})
            return
        await super().__call__(scope, receive, send)

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except HTTPException as error:
            posix = path.replace("\\", "/")
            if error.status_code != 404 or posix.startswith(API_PREFIXES) or "." in posix.rsplit("/", 1)[-1]:
                raise
            return FileResponse(Path(str(self.directory)) / "index.html")


def mount_frontend(app: FastAPI, dist: Path) -> bool:
    """Mount the built UI last so API and WebSocket routes always win."""
    if not (dist / "index.html").is_file():
        return False
    app.mount("/", SPAStaticFiles(directory=dist, html=True), name="frontend")
    return True
