"""Verify production Vue routing without connecting to a database."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.frontend import SinglePageApp


class FrontendHostingTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        directory = Path(self.temp.name)
        (directory / "index.html").write_text(
            '<html><meta property="og:url" content="__PUBLIC_SITE_URL__/"></html>',
            encoding="utf-8",
        )
        (directory / "assets").mkdir()
        (directory / "assets" / "app-123.js").write_text("console.log('ready')", encoding="utf-8")
        app = FastAPI(docs_url=None, openapi_url=None, redoc_url=None)

        @app.get("/api/example")
        def example():
            return {"ok": True}

        app.mount("/", SinglePageApp(directory, "https://pig.example"))
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_index_and_deep_links_use_public_metadata(self):
        for path in ["/", "/index.html", "/admin/data", "/genes/ENSSSCG0001.1"]:
            with self.subTest(path=path):
                response = self.client.get(path, headers={"Accept": "text/html"})
                self.assertEqual(response.status_code, 200)
                self.assertIn('content="https://pig.example/"', response.text)
                self.assertEqual(response.headers["cache-control"], "no-cache")

    def test_assets_have_immutable_cache_headers(self):
        response = self.client.get("/assets/app-123.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn("immutable", response.headers["cache-control"])

    def test_api_routes_still_return_json(self):
        self.assertEqual(self.client.get("/api/example").json(), {"ok": True})

    def test_missing_api_assets_and_disabled_docs_remain_404(self):
        for path in ["/api/missing", "/health/missing", "/docs", "/openapi.json", "/assets/missing.js", "/mock_tracks/missing.bed"]:
            with self.subTest(path=path):
                response = self.client.get(path, headers={"Accept": "text/html"})
                self.assertEqual(response.status_code, 404)

    def test_directory_traversal_cannot_read_backend_files(self):
        response = self.client.get("/%2e%2e/backend/.env")
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
