"""Unit and API tests for analyzer.diagnostics scorecards."""

from __future__ import annotations

from pathlib import Path

from analyzer.diagnostics import (
    compute_function_diagnostic_stats,
    evaluate_project_diagnostics,
    rollup_portfolio_diagnostics,
)
from app import create_app
from config import TestingConfig


def test_compute_function_diagnostic_stats_empty_and_active() -> None:
    empty = compute_function_diagnostic_stats([])
    assert empty["function_count"] == 0 and empty["avg_maintainability"] == 100.0
    stats = compute_function_diagnostic_stats([
        {"name": "calc", "cyclomatic_complexity": 7, "maintainability_index": 72.0, "exceptions": [{"exception_type": "ValueError"}], "boundaries": [{}]},
    ])
    assert stats["high_complexity_count"] == 1 and stats["exception_hazard_count"] == 1


def test_evaluate_project_diagnostics_grading() -> None:
    res = evaluate_project_diagnostics(
        {"id": 1, "name": "Demo"},
        [{"name": "add", "cyclomatic_complexity": 1, "maintainability_index": 96.0, "exceptions": [], "boundaries": []}],
        [{"status": "approved", "is_duplicate": 0, "assertion_quality_score": 92}],
        {"overall_score": 90.0},
    )
    assert res["grade"] == "A" and res["readiness_score"] >= 85.0
    rollup = rollup_portfolio_diagnostics([res])
    assert rollup["project_count"] == 1 and rollup["grade_distribution"]["A"] == 1


def test_diagnostics_api_endpoints(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "diag.db"
        EXTRACTED_FOLDER = tmp_path / "ext"
        GENERATED_TESTS_FOLDER = tmp_path / "gen"
        REPORTS_FOLDER = tmp_path / "rep"

    client = create_app(LocalCfg).test_client()
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    one = client.get(f"/api/projects/{pid}/diagnostics")
    assert one.status_code == 200 and "grade" in one.get_json()["diagnostics"]
    port = client.get("/api/analytics/diagnostics")
    assert port.status_code == 200 and port.get_json()["portfolio"]["project_count"] == 1


def test_rollup_orders_weakest_first() -> None:
    low = evaluate_project_diagnostics({"id": 2, "name": "Beta"}, [], [], {"overall_score": 10.0})
    high = evaluate_project_diagnostics({"id": 1, "name": "Alpha"}, [], [{"status": "approved", "is_duplicate": 0, "assertion_quality_score": 95}], {"overall_score": 95.0})
    res = rollup_portfolio_diagnostics([high, low])
    assert res["projects"][0]["project_name"] == "Beta"


def test_empty_portfolio_rollup() -> None:
    res = rollup_portfolio_diagnostics([])
    assert res["project_count"] == 0 and res["average_readiness_score"] == 0.0


def test_portfolio_headline_present() -> None:
    res = rollup_portfolio_diagnostics([])
    assert "No projects" in res["headline"]
