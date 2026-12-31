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
