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


def test_api_sample_full_flow(tmp_path: Path) -> None:
    client = _client(tmp_path)
    res = client.post("/api/projects/sample/calculator")
    assert res.status_code == 201
    pid = res.get_json()["id"]

    assert client.get(f"/api/projects/{pid}/functions").status_code == 200
    sc = client.get(f"/api/projects/{pid}/scenarios")
    assert sc.status_code == 200 and sc.get_json()["count"] >= 1
    cov = client.get(f"/api/projects/{pid}/coverage")
    assert cov.status_code == 200 and "overall_score" in cov.get_json()["coverage"]
    recs = client.get(f"/api/projects/{pid}/recommendations")
    assert recs.status_code == 200
    qual = client.get(f"/api/projects/{pid}/quality-metrics")
    assert qual.status_code == 200
    execs = client.get(f"/api/projects/{pid}/executions")
    assert execs.status_code == 200


def test_api_missing_sample_and_project(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.post("/api/projects/sample/unknown_key").status_code == 404
    assert client.get("/api/projects/99999/coverage").status_code == 404
    assert client.get("/api/projects/99999/recommendations").status_code == 404


def test_api_suites_and_history(tmp_path: Path) -> None:
    client = _client(tmp_path)
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    assert client.get(f"/api/projects/{pid}/suites").get_json()["count"] >= 1
    assert client.get(f"/api/projects/{pid}/history").get_json()["count"] >= 1


def test_api_suites_history_404(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.get("/api/projects/99999/suites").status_code == 404
    assert client.get("/api/projects/99999/history").status_code == 404


def test_api_patch_scenario_status(tmp_path: Path) -> None:
    client = _client(tmp_path)
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    first_id = client.get(f"/api/projects/{pid}/scenarios").get_json()["scenarios"][0]["id"]
    assert client.patch(f"/api/scenarios/{first_id}/status", json={"status": "bogus"}).status_code == 400
    ok = client.patch(f"/api/scenarios/{first_id}/status", json={"status": "approved"})
    assert ok.status_code == 200 and ok.get_json()["status"] == "approved"


def test_api_create_custom_scenario(tmp_path: Path) -> None:
    client = _client(tmp_path)
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    fns = client.get(f"/api/projects/{pid}/functions").get_json()["functions"]
    fn_id = next(f["id"] for f in fns if f["name"] != "__init__")
    created = client.post(f"/api/functions/{fn_id}/scenarios", json={"title": "Custom API Check", "raw_args": "[2, 3]", "expected_value": "5"})
    assert created.status_code == 201 and created.get_json()["scenario"]["title"] == "Custom API Check"
    assert client.post("/api/functions/99999/scenarios", json={"title": "Missing"}).status_code == 404


def test_api_scenarios_category_filter(tmp_path: Path) -> None:
    client = _client(tmp_path)
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    pos = client.get(f"/api/projects/{pid}/scenarios?category=positive").get_json()["scenarios"]
    assert all(s["category"] == "positive" for s in pos)


def test_api_patch_missing_scenario(tmp_path: Path) -> None:
    client = _client(tmp_path)
    resp = client.patch("/api/scenarios/99999/status", json={"status": "approved"})
    assert resp.status_code == 404


def test_api_health_reflects_sample_ingest(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.get("/api/health").get_json()["project_count"] == 0
    client.post("/api/projects/sample/calculator")
    assert client.get("/api/health").get_json()["project_count"] == 1
