"""Tests for CSV and PDF report export services."""

from __future__ import annotations

from pathlib import Path

from app import create_app
from config import TestingConfig


def test_csv_export_route_for_sample_project(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "csv.db"
        EXTRACTED_FOLDER = tmp_path / "ext"
        GENERATED_TESTS_FOLDER = tmp_path / "gen"
        REPORTS_FOLDER = tmp_path / "rep"

    client = create_app(LocalCfg).test_client()
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    resp = client.post(f"/reports/generate/{pid}", data={"report_type": "csv_matrix"})
    assert resp.status_code == 200
    assert "text/csv" in resp.content_type


def test_pdf_export_route(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "pdf.db"
        EXTRACTED_FOLDER = tmp_path / "ext2"
        GENERATED_TESTS_FOLDER = tmp_path / "gen2"
        REPORTS_FOLDER = tmp_path / "rep2"

    client = create_app(LocalCfg).test_client()
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    resp = client.post(f"/reports/generate/{pid}")
    assert resp.status_code in (200, 302)
