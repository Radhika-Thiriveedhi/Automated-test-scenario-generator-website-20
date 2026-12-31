"""Unit tests for execution summary and pytest output parser."""

from __future__ import annotations

from execution.execution_result_parser import parse_pytest_output
from execution.execution_summary import build_execution_summary


def test_build_execution_summary_empty_and_non_empty() -> None:
    empty = build_execution_summary([])
    assert empty["total_runs"] == 0 and empty["pass_rate_pct"] == 0.0
    populated = build_execution_summary([{"total_tests": 10, "passed_tests": 8, "failed_tests": 1, "error_tests": 1, "duration_seconds": 1.25}])
    assert populated["total_passed"] == 8 and populated["pass_rate_pct"] == 80.0


def test_parse_pytest_output_counts() -> None:
    out = "tests/test_sample.py::test_a PASSED\ntests/test_sample.py::test_b FAILED\n1 passed, 1 failed in 0.25s"
    parsed = parse_pytest_output(out)
    assert parsed["passed_tests"] >= 1 or parsed["total_tests"] >= 1


def test_multi_run_execution_summary() -> None:
    res = build_execution_summary([
        {"total_tests": 4, "passed_tests": 4, "failed_tests": 0, "error_tests": 0, "duration_seconds": 0.4},
        {"total_tests": 6, "passed_tests": 6, "failed_tests": 0, "error_tests": 0, "duration_seconds": 0.6},
    ])
    assert res["total_runs"] == 2 and res["pass_rate_pct"] == 100.0


def test_api_execution_endpoint_empty_runs(tmp_path) -> None:
    from app import create_app
    from config import TestingConfig

    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "exec_ep.db"

    client = create_app(LocalCfg).test_client()
    pid = client.post("/api/projects", json={"name": "ExecProj"}).get_json()["id"]
    res = client.get(f"/api/projects/{pid}/executions")
    assert res.status_code == 200 and res.get_json()["summary"]["total_runs"] == 0


def test_execution_zero_tests() -> None:
    assert build_execution_summary([{"total_tests": 0, "passed_tests": 0, "failed_tests": 0, "error_tests": 0, "duration_seconds": 0.0}])["pass_rate_pct"] == 0.0
