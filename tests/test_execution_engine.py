"""Tests for isolated Pytest execution engine (execution.test_runner)."""

from pathlib import Path

from execution.test_runner import TestRunner


def test_executes_generated_suite_in_isolated_sandbox(tmp_path: Path):
    target_mod = tmp_path / "eligibility.py"
    target_mod.write_text(
        '''def check_age(age):
    if age < 0:
        return "Invalid age"
    elif age >= 18:
        return "Eligible"
    return "Not eligible"
''',
        encoding="utf-8",
    )

    test_code = '''import pytest
from eligibility import check_age

def test_eligible():
    assert check_age(25) == "Eligible"

def test_not_eligible():
    assert check_age(15) == "Not eligible"

def test_negative():
    assert check_age(-1) == "Invalid age"
'''
    runner = TestRunner()
    res = runner.run_suite(tmp_path, test_code, run_label="Eligibility Smoke")
    assert res["status"] == "passed"
    assert res["total_tests"] == 3
    assert res["passed_tests"] == 3
    assert res["failed_tests"] == 0
    assert res["dynamic_coverage"] is not None
    assert res["dynamic_coverage"]["percent_covered"] == 100.0
