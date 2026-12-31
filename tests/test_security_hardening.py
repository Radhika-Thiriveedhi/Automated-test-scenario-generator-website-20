"""Tests for HTTP security headers, CSRF enforcement, and sandbox environment scrubbing."""

from __future__ import annotations

from pathlib import Path

from app import create_app
from config import TestingConfig
from utils.security import build_restricted_env


class CsrfTestConfig(TestingConfig):
    WTF_CSRF_ENABLED = True


def test_security_headers_attached(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "sec.db"

    app = create_app(LocalCfg)
    client = app.test_client()
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "SAMEORIGIN"
    assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"
    assert "base-uri 'self'" in (resp.headers.get("Content-Security-Policy") or "")


def test_csrf_rejects_post_without_token(tmp_path: Path) -> None:
    class LocalCfg(CsrfTestConfig):
        DATABASE_PATH = tmp_path / "csrf.db"

    app = create_app(LocalCfg)
    client = app.test_client()
    resp = client.post("/api/missing", data={})
    assert resp.status_code == 403
    assert resp.get_json()["status"] == 403


def test_restricted_env_scrubs_secrets(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("TOP_SECRET_API_KEY", "should-not-leak")
    env = build_restricted_env(tmp_path)
    assert "TOP_SECRET_API_KEY" not in env
    assert env["PYTHONPATH"] == str(tmp_path.resolve())
    assert env["PYTHONDONTWRITEBYTECODE"] == "1"


def test_api_unknown_returns_json_404(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "notfound.db"

    app = create_app(LocalCfg)
    resp = app.test_client().get("/api/does-not-exist")
    assert resp.status_code == 404
    assert resp.get_json()["error"] == "Resource not found"


def test_api_cache_control_no_store(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "cache.db"

    resp = create_app(LocalCfg).test_client().get("/api/health")
    assert "no-store" in (resp.headers.get("Cache-Control") or "")
