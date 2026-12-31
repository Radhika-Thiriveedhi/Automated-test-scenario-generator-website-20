"""Unit tests for complexity, loop, return-type, and AST code analysis engine."""

from __future__ import annotations

import ast
from pathlib import Path

from analyzer.code_analysis_engine import CodeAnalysisEngine
from analyzer.loop_analyzer import analyze_loops
from analyzer.return_type_analyzer import analyze_returns
from scanner.scan_engine import ScanEngine


def test_loop_and_return_type_inference() -> None:
    src = "def total(nums: list[int]) -> int:\n    acc = 0\n    for n in nums:\n        acc += n\n    return acc\n"
    fn = ast.parse(src).body[0]
    loops = analyze_loops(fn)
    assert len(loops) == 1
    ret_info = analyze_returns(fn, "int")
    assert "int" in ret_info["inferred_return_type"]


def test_code_analysis_engine_profiles_scanned_project(tmp_path: Path) -> None:
    src = "def grade(score: int) -> str:\n    if score < 0:\n        raise ValueError('bad')\n    return 'pass' if score >= 50 else 'fail'\n"
    (tmp_path / "grade.py").write_text(src, encoding="utf-8")
    scan = ScanEngine().scan(tmp_path)
    report = CodeAnalysisEngine().analyze_scan(scan)
    fn_metrics = report["functions"][0]
    assert fn_metrics["cyclomatic_complexity"] >= 3
    assert len(fn_metrics["exceptions"]) >= 1


def test_input_type_hints() -> None:
    from analyzer.input_type_analyzer import analyze_input_types

    specs = analyze_input_types([
        {"name": "self", "kind": "self", "inferred_type": "any"},
        {"name": "is_active", "kind": "positional", "inferred_type": "bool", "has_default": True, "default_value": "False"},
    ])
    assert len(specs) == 1 and specs[0]["expected_type"] == "bool"
