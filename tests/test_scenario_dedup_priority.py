"""Tests for scenario duplicate tagging and risk-based priority elevation."""

from __future__ import annotations

from pathlib import Path

from analyzer.code_analysis_engine import CodeAnalysisEngine
from generator.test_scenario_generator import TestScenarioGenerator
from scanner.scan_engine import ScanEngine


def test_high_complexity_function_generates_multi_category_suite(tmp_path: Path) -> None:
    src = (
        "def classify(x: int, flag: bool = False) -> str:\n"
        "    if x < 0:\n"
        "        raise ValueError('neg')\n"
        "    if flag and x > 100:\n"
        "        return 'vip'\n"
        "    if x > 10:\n"
        "        return 'std'\n"
        "    return 'basic'\n"
    )
    (tmp_path / "classify.py").write_text(src, encoding="utf-8")
    scan = ScanEngine().scan(tmp_path)
    record = CodeAnalysisEngine().analyze_scan(scan)["functions"][0]
    scenarios = TestScenarioGenerator().generate_for_function(record)
    categories = {s["category"] for s in scenarios}
    assert {"positive", "boundary", "exception"}.issubset(categories)


def test_assertion_quality_bounds() -> None:
    from generator.assertion_generator import score_assertion_quality

    s1 = score_assertion_quality("assert add(1, 2) == 3", "3", "", "positive")
    s2 = score_assertion_quality("assert res is not None", "", "", "edge")
    assert 0 <= s2 <= s1 <= 100
