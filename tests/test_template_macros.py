"""Verify refactored Jinja macro templates render cleanly."""

from __future__ import annotations

from pathlib import Path

from app import create_app
from config import TestingConfig


def test_macro_backed_views_render_200(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "macros.db"

    app = create_app(LocalCfg)
    client = app.test_client()
    for path in ("/dashboard", "/analysis", "/classes", "/functions", "/coverage", "/execution", "/recommendations", "/history", "/test-cases", "/test-suites"):
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.status_code}"
        assert "All Projects" in resp.get_data(as_text=True)
