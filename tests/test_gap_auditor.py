"""Unit and API tests for coverage.coverage_gap_auditor."""

from __future__ import annotations

from pathlib import Path

from app import create_app
from config import TestingConfig
from coverage.coverage_gap_auditor import audit_function_gaps, build_gap_audit_report


def test_audit_flags_missing_exception_and_empty_scenarios() -> None:
    fns = [
        {"id": 1, "name": "risky", "qualified_name": "risky", "cyclomatic_complexity": 5, "branches": [], "exceptions": []},
        {"id": 2, "name": "guard", "qualified_name": "guard", "cyclomatic_complexity": 2, "branches": [], "exceptions": [{"exception_type": "ValueError"}]},
    ]
    cases = [{"id": 10, "function_id": 2, "category": "positive", "status": "approved", "is_duplicate": 0}]
    res = audit_function_gaps(fns, cases)
    assert res["functions_with_gaps"] == 2
    assert res["items"][0]["severity"] == "critical"
    assert "missing_exception_case" in res["items"][1]["missing_flags"]


def test_build_gap_audit_report_counts_failed_runs() -> None:
    rep = build_gap_audit_report({"id": 7, "name": "Pkg"}, [], [], [{"failed_tests": 2, "error_tests": 0}])
    assert rep["runs_with_failures"] == 1 and rep["compliance_pct"] == 100.0


def test_gap_audit_api(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "gap.db"
        EXTRACTED_FOLDER = tmp_path / "ext"
        GENERATED_TESTS_FOLDER = tmp_path / "gen"
        REPORTS_FOLDER = tmp_path / "rep"

    client = create_app(LocalCfg).test_client()
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    assert client.get(f"/api/projects/{pid}/gap-audit").status_code == 200
    assert client.get("/api/analytics/gap-audit").get_json()["project_count"] == 1


def test_under_branched_flag_triggers() -> None:
    fns = [{"id": 5, "name": "branchy", "qualified_name": "branchy", "cyclomatic_complexity": 4, "branches": [{"branch_id": "B1"}, {"branch_id": "B2"}, {"branch_id": "B3"}], "exceptions": []}]
    cases = [{"id": 1, "function_id": 5, "category": "positive", "status": "approved", "is_duplicate": 0}]
    res = audit_function_gaps(fns, cases)
    assert "under_branched" in res["items"][0]["missing_flags"]


def test_gap_audit_missing_project_404(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "gap404.db"

    assert create_app(LocalCfg).test_client().get("/api/projects/99999/gap-audit").status_code == 404


def test_severity_counts_keys() -> None:
    res = audit_function_gaps([], [])
    assert res["severity_counts"] == {"critical": 0, "high": 0, "ok": 0}
