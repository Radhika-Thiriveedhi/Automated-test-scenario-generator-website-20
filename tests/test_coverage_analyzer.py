"""Unit tests for coverage.coverage_analyzer."""

from coverage.coverage_analyzer import CoverageAnalyzer


def test_computes_function_and_branch_coverage():
    functions = [
        {
            "id": 1,
            "name": "check_age",
            "qualified_name": "check_age",
            "relative_path": "app.py",
            "cyclomatic_complexity": 3,
            "loc": 7,
            "branches": [
                {"branch_id": "B1", "condition": "age < 0"},
                {"branch_id": "B2", "condition": "age >= 18"},
            ],
            "boundaries": [],
            "exceptions": [],
        },
        {
            "id": 2,
            "name": "untested_fn",
            "qualified_name": "untested_fn",
            "relative_path": "app.py",
            "cyclomatic_complexity": 1,
            "loc": 3,
            "branches": [{"branch_id": "B1", "condition": "default"}],
            "boundaries": [],
            "exceptions": [],
        },
    ]
    test_cases = [
        {
            "id": 10,
            "function_id": 1,
            "category": "positive",
            "status": "approved",
            "is_duplicate": False,
            "covered_branches": ["B1"],
        }
    ]
    res = CoverageAnalyzer().analyze(functions, test_cases)
    assert res["total_functions"] == 2
    assert res["tested_functions"] == 1
    assert res["function_coverage_pct"] == 50.0
    assert res["covered_branches"] == 1
    assert res["total_branches"] == 3
    assert any(g["gap_type"] == "Untested Function" for g in res["details"]["missing_gaps"])
