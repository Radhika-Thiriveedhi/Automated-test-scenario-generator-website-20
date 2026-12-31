"""End-to-end TestForge journey across web pages and JSON APIs."""

from __future__ import annotations

from pathlib import Path

from app import create_app
from config import TestingConfig


def test_e2e_sample_project_journey(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "e2e.db"
        EXTRACTED_FOLDER = tmp_path / "ext"
        GENERATED_TESTS_FOLDER = tmp_path / "gen"
        REPORTS_FOLDER = tmp_path / "rep"

    client = create_app(LocalCfg).test_client()
    created = client.post("/api/projects/sample/ecommerce")
    assert created.status_code == 201
    pid = created.get_json()["id"]

    for route in (
        f"/dashboard?project_id={pid}",
        f"/projects/{pid}",
        f"/analysis?project_id={pid}",
        f"/test-cases?project_id={pid}",
        f"/coverage?project_id={pid}",
        f"/reports?project_id={pid}",
    ):
        assert client.get(route).status_code == 200
