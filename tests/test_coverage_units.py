"""Unit tests for coverage calculation and missing test detection."""

from __future__ import annotations

from coverage.coverage_analyzer import CoverageAnalyzer
from coverage.coverage_calculator import calculate_overall_coverage


def test_overall_coverage_weighted_calculation() -> None:
    res = calculate_overall_coverage(
        {"function_coverage_pct": 80.0},
        {"branch_coverage_pct": 60.0},
        {"line_coverage_pct": 70.0},
    )
    assert 60.0 <= res["overall_score"] <= 80.0


def test_coverage_analyzer_flags_untested_functions() -> None:
    fns = [{"id": 1, "name": "foo", "qualified_name": "foo", "loc": 5, "cyclomatic_complexity": 2, "branches": [], "boundaries": [], "exceptions": []}]
    res = CoverageAnalyzer().analyze(fns, [])
    assert res["function_coverage_pct"] == 0.0
    assert len(res["details"]["missing_gaps"]) >= 1
