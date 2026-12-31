"""Integration tests for TestForge Flask HTML feature blueprints."""

from __future__ import annotations

from pathlib import Path

from app import create_app
from config import TestingConfig


def _web_client(tmp_path: Path):
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "web.db"
        EXTRACTED_FOLDER = tmp_path / "ext"
        GENERATED_TESTS_FOLDER = tmp_path / "gen"
        REPORTS_FOLDER = tmp_path / "rep"

    return create_app(LocalCfg).test_client()


def test_projects_and_upload_pages_render(tmp_path: Path) -> None:
    client = _web_client(tmp_path)
    assert client.get("/projects").status_code == 200
    assert client.get("/upload").status_code == 200
    pid = client.post("/api/projects/sample/student_management").get_json()["id"]
    assert client.get(f"/projects/{pid}").status_code == 200
    assert client.get(f"/projects/{pid}/files").status_code == 200


def test_analysis_sub_views_render(tmp_path: Path) -> None:
    client = _web_client(tmp_path)
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    for suffix in ("/analysis", "/functions", "/classes", "/analysis/conditions", "/analysis/complexity", "/parameters"):
        assert client.get(f"{suffix}?project_id={pid}").status_code == 200


def test_coverage_and_execution_views_render(tmp_path: Path) -> None:
    client = _web_client(tmp_path)
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    for url in (
        f"/coverage?project_id={pid}",
        f"/coverage/functions?project_id={pid}",
        f"/coverage/branches?project_id={pid}",
        f"/coverage/missing?project_id={pid}",
        f"/execution?project_id={pid}",
        f"/execution/failed?project_id={pid}",
        f"/recommendations?project_id={pid}",
    ):
        assert client.get(url).status_code == 200


def test_history_and_suites_views_render(tmp_path: Path) -> None:
    client = _web_client(tmp_path)
    pid = client.post("/api/projects/sample/ecommerce").get_json()["id"]
    assert client.get(f"/history?project_id={pid}").status_code == 200
    assert client.get(f"/test-suites?project_id={pid}").status_code == 200


def test_bulk_approve_and_deduplicate_routes(tmp_path: Path) -> None:
    client = _web_client(tmp_path)
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    r1 = client.post("/test-cases/bulk-approve", data={"project_id": str(pid)}, follow_redirects=True)
    r2 = client.post("/test-cases/deduplicate", data={"project_id": str(pid)}, follow_redirects=True)
    assert r1.status_code == 200 and r2.status_code == 200


def test_download_suite_file(tmp_path: Path) -> None:
    client = _web_client(tmp_path)
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    suites = client.get(f"/api/projects/{pid}/suites").get_json()["suites"]
    assert suites
    dl = client.get(f"/test-suites/{suites[0]['id']}/download")
    assert dl.status_code == 200


def test_function_details_page(tmp_path: Path) -> None:
    client = _web_client(tmp_path)
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    fn_id = client.get(f"/api/projects/{pid}/functions").get_json()["functions"][0]["id"]
    resp = client.get(f"/functions/{fn_id}")
    assert resp.status_code == 200


def test_case_detail_view(tmp_path: Path) -> None:
    client = _web_client(tmp_path)
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    tc_id = client.get(f"/api/projects/{pid}/scenarios").get_json()["scenarios"][0]["id"]
    assert client.get(f"/test-cases/{tc_id}").status_code == 200
