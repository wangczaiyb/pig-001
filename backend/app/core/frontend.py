"""Serve the built Vue application and API on the same public origin."""
from html import escape
from pathlib import Path

from starlette.datastructures import Headers, URL
from starlette.exceptions import HTTPException
from starlette.responses import HTMLResponse
from starlette.staticfiles import StaticFiles
from starlette.types import Scope


class SinglePageApp(StaticFiles):
    def __init__(self, directory: Path, public_site_url: str = ""):
        super().__init__(directory=directory, html=True)
        self.index_html = (directory / "index.html").read_text(encoding="utf-8")
        self.public_site_url = public_site_url.rstrip("/")

    def index_response(self, scope: Scope) -> HTMLResponse:
        origin = self.public_site_url or str(
            URL(scope=scope).replace(path="", query="", fragment="")
        ).rstrip("/")
        html = self.index_html.replace("__PUBLIC_SITE_URL__", escape(origin, quote=True))
        return HTMLResponse(html, headers={"Cache-Control": "no-cache"})

    async def get_response(self, path: str, scope: Scope):
        path = path.replace("\\", "/")
        first_segment = path.split("/", 1)[0]
        # An unknown API or disabled documentation endpoint must remain a 404.
        if first_segment in {"api", "health", "docs", "redoc", "openapi.json"}:
            raise HTTPException(status_code=404)
        if path in {"", ".", "index.html"}:
            return self.index_response(scope)
        try:
            response = await super().get_response(path, scope)
        except HTTPException as exc:
            wants_html = "text/html" in Headers(scope=scope).get("accept", "")
            if exc.status_code == 404 and wants_html and first_segment not in {"assets", "mock_tracks"}:
                return self.index_response(scope)
            raise
        if first_segment == "assets":
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response
