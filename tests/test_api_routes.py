"""Integration tests for TestForge /api/* REST endpoints."""

from __future__ import annotations

from pathlib import Path

from app import create_app
from config import TestingConfig


def _client(tmp_path: Path):
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "api.db"
        EXTRACTED_FOLDER = tmp_path / "extracted"
        GENERATED_TESTS_FOLDER = tmp_path / "gen"
        REPORTS_FOLDER = tmp_path / "reports"

    return create_app(LocalCfg).test_client()


def test_api_health_and_dashboard(tmp_path: Path) -> None:
    client = _client(tmp_path)
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.get_json()["status"] == "ok"
    d = client.get("/api/dashboard")
    assert d.status_code == 200
    assert d.get_json()["total_projects"] == 0


def test_api_projects_crud_flow(tmp_path: Path) -> None:
    client = _client(tmp_path)
    bad = client.post("/api/projects", json={"name": "   "})
    assert bad.status_code == 400

    created = client.post("/api/projects", json={"name": "API Sample", "description": "Smoke"})
    assert created.status_code == 201
    pid = created.get_json()["id"]

    detail = client.get(f"/api/projects/{pid}")
    assert detail.status_code == 200
    assert detail.get_json()["project"]["name"] == "API Sample"

    deleted = client.delete(f"/api/projects/{pid}")
    assert deleted.status_code == 200
    assert client.get(f"/api/projects/{pid}").status_code == 404


def test_api_list_projects(tmp_path: Path) -> None:
    client = _client(tmp_path)
    client.post("/api/projects", json={"name": "Alpha"})
    resp = client.get("/api/projects")
    assert resp.status_code == 200
    assert len(resp.get_json()["projects"]) == 1
