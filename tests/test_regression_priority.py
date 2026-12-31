"""Unit and API tests for execution.regression_ranker."""

from __future__ import annotations

from pathlib import Path

from app import create_app
from config import TestingConfig
from execution.regression_ranker import (
    compute_function_regression_priority,
    rank_project_regression_queue,
    rollup_portfolio_regression_queue,
)


def test_compute_function_regression_priority_tiers() -> None:
    hot = compute_function_regression_priority({"id": 1, "name": "critical", "cyclomatic_complexity": 6, "exceptions": [{}], "branches": [{}, {}]}, [])
    cool = compute_function_regression_priority({"id": 2, "name": "simple", "cyclomatic_complexity": 1, "exceptions": [], "branches": []}, [{"status": "approved", "is_duplicate": 0}])
    assert hot["regression_tier"] == "Tier-1 Immediate"
    assert cool["regression_tier"] == "Tier-3 Standard"


def test_project_regression_queue_ordering() -> None:
    fns = [{"id": 1, "name": "__init__"}, {"id": 2, "name": "low", "cyclomatic_complexity": 1}, {"id": 3, "name": "high", "cyclomatic_complexity": 8}]
    res = rank_project_regression_queue({"id": 1, "name": "OrderPkg"}, fns, [])
    assert res["function_count"] == 2 and res["queue"][0]["qualified_name"] == "high"


def test_regression_api_endpoints(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "reg.db"
        EXTRACTED_FOLDER = tmp_path / "ext"
        GENERATED_TESTS_FOLDER = tmp_path / "gen"
        REPORTS_FOLDER = tmp_path / "rep"

    client = create_app(LocalCfg).test_client()
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    r1 = client.get(f"/api/projects/{pid}/regression-priority")
    assert r1.status_code == 200 and r1.get_json()["regression_priority"]["function_count"] >= 1
    r2 = client.get("/api/analytics/regression-priority")
    assert r2.status_code == 200 and r2.get_json()["portfolio"]["project_count"] == 1


def test_regression_api_404(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "reg404.db"

    assert create_app(LocalCfg).test_client().get("/api/projects/99999/regression-priority").status_code == 404


def test_failed_runs_elevate_grade_c() -> None:
    res = rank_project_regression_queue({"id": 5, "name": "Flaky"}, [{"id": 1, "name": "ok", "cyclomatic_complexity": 1}], [{"function_id": 1, "status": "approved"}], [{"failed_tests": 1}])
    assert res["regression_grade"] == "Grade C" and res["failed_execution_runs"] == 1


def test_grade_a_clean_project() -> None:
    res = rank_project_regression_queue({"id": 6, "name": "Clean"}, [{"id": 1, "name": "ok", "cyclomatic_complexity": 1}], [{"function_id": 1, "status": "approved"}], [])
    assert res["regression_grade"] == "Grade A"


def test_regression_endpoint_security_headers(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "reghdr.db"

    resp = create_app(LocalCfg).test_client().get("/api/analytics/regression-priority")
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("Cross-Origin-Opener-Policy") == "same-origin"
    assert "no-store" in (resp.headers.get("Cache-Control") or "")


def test_top_targets_capped_at_five() -> None:
    fns = [{"id": i, "name": f"f{i}", "cyclomatic_complexity": i} for i in range(1, 9)]
    res = rank_project_regression_queue({"id": 7, "name": "Many"}, fns, [])
    assert len(res["top_targets"]) == 5


def test_empty_regression_portfolio() -> None:
    res = rollup_portfolio_regression_queue([])
    assert res["project_count"] == 0 and "No projects" in res["headline"]


def test_multi_project_tier1_sort() -> None:
    q_low = {"project_id": 1, "project_name": "Low", "tier1_count": 0, "failed_execution_runs": 0}
    q_high = {"project_id": 2, "project_name": "High", "tier1_count": 4, "failed_execution_runs": 1}
    res = rollup_portfolio_regression_queue([q_low, q_high])
    assert res["total_tier1_hotspots"] == 4 and res["projects"][0]["project_name"] == "High"


def test_rejected_ignored_in_regression() -> None:
    fn = {"id": 9, "name": "pay", "cyclomatic_complexity": 4}
    cases = [{"status": "rejected", "is_duplicate": 0}, {"status": "approved", "is_duplicate": 1}]
    res = compute_function_regression_priority(fn, cases)
    assert res["approved_scenarios"] == 0 and res["total_scenarios"] == 0


def test_tier2_boundary() -> None:
    fn = {"id": 10, "name": "mid", "cyclomatic_complexity": 3}
    res = compute_function_regression_priority(fn, [{"status": "approved", "is_duplicate": 0}])
    assert res["regression_tier"] in ("Tier-2 Elevated", "Tier-3 Standard")
