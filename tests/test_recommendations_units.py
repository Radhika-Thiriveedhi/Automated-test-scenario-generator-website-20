"""Unit tests for priority calculator and recommendation engine."""

from __future__ import annotations

from recommendations.priority_calculator import calculate_priority
from recommendations.recommendation_engine import RecommendationEngine


def test_calculate_priority_orders_severity() -> None:
    high_score, high_lbl = calculate_priority(8, "exception_gap", 2)
    low_score, _ = calculate_priority(1, "weak_assertion", 1)
    assert high_score > low_score
    assert high_lbl in ("critical", "high")


def test_recommendation_engine_flags_untested_function() -> None:
    fns = [{"id": 1, "name": "calc", "qualified_name": "calc", "cyclomatic_complexity": 6, "boundaries": [], "exceptions": []}]
    cov_payload = {"details": {"missing_gaps": [{"function_id": 1, "gap_type": "Untested Function", "severity": "High", "detail": "0 tests"}]}}
    recs = RecommendationEngine().generate(fns, [], cov_payload)
    assert len(recs) >= 1


def test_weak_assertion_recommendation() -> None:
    fns = [{"id": 2, "name": "noop", "qualified_name": "noop", "cyclomatic_complexity": 1, "boundaries": [], "exceptions": []}]
    cases = [{"id": 10, "function_id": 2, "status": "draft", "is_duplicate": 0, "assertion_quality_score": 40, "test_function_name": "test_noop"}]
    recs = RecommendationEngine().generate(fns, cases, {"details": {"missing_gaps": []}})
    assert any(r["category"] == "weak_assertion" for r in recs)
