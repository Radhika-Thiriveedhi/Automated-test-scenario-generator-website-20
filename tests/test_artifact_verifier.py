"""Unit and API tests for execution.artifact_verifier."""

from __future__ import annotations

from pathlib import Path

from app import create_app
from config import TestingConfig
from execution.artifact_verifier import verify_pytest_script_source, verify_report_file, verify_suite_file


def test_verify_pytest_script_source_detects_syntax_and_assertions() -> None:
    ok = verify_pytest_script_source("def test_one():\n    assert 1 + 1 == 2\n")
    assert ok["syntax_valid"] and ok["test_function_count"] == 1 and ok["assert_count"] == 1
    bad = verify_pytest_script_source("def test_broken(:\n")
    assert not bad["syntax_valid"]


def test_verify_suite_and_report_files(tmp_path: Path) -> None:
    suite = tmp_path / "test_gen.py"
    suite.write_text("import pytest\ndef test_err():\n    with pytest.raises(ValueError):\n        raise ValueError()\n", encoding="utf-8")
    assert verify_suite_file(suite)["assert_count"] == 1
    pdf = tmp_path / "rep.pdf"
    pdf.write_bytes(b"%PDF-1.4 sample")
    assert verify_report_file(pdf)["valid_signature"] is True


def test_api_verify_project_artifacts(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "art.db"
        EXTRACTED_FOLDER = tmp_path / "ext"
        GENERATED_TESTS_FOLDER = tmp_path / "gen"
        REPORTS_FOLDER = tmp_path / "rep"

    client = create_app(LocalCfg).test_client()
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    resp = client.get(f"/api/projects/{pid}/verify-artifacts")
    assert resp.status_code == 200 and resp.get_json()["all_suites_valid"] is True


def test_missing_suite_and_bad_pdf(tmp_path: Path) -> None:
    assert verify_suite_file(tmp_path / "nope.py")["exists"] is False
    bad_pdf = tmp_path / "fake.pdf"
    bad_pdf.write_bytes(b"NOT_A_PDF")
    assert verify_report_file(bad_pdf)["valid_signature"] is False


def test_verify_artifacts_404(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "art404.db"

    assert create_app(LocalCfg).test_client().get("/api/projects/99999/verify-artifacts").status_code == 404


def test_async_test_and_csv_report(tmp_path: Path) -> None:
    res = verify_pytest_script_source("async def test_async_ok():\n    assert True\n")
    assert res["test_function_count"] == 1
    csv_f = tmp_path / "export.csv"
    csv_f.write_text("col1,col2\n1,2\n", encoding="utf-8")
    assert verify_report_file(csv_f)["valid_signature"] is True
