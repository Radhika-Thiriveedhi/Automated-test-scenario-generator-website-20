"""Pandas-backed execution summary and pass-rate aggregation."""

from __future__ import annotations

from typing import Any

import pandas as pd


def build_execution_summary(executions: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate execution history metrics using Pandas."""
    if not executions:
        return {
            "total_runs": 0,
            "total_executed_tests": 0,
            "total_passed": 0,
            "total_failed": 0,
            "pass_rate_pct": 0.0,
            "avg_duration": 0.0,
        }

    df = pd.DataFrame(executions)
    total_tests = int(df["total_tests"].sum())
    passed = int(df["passed_tests"].sum())
    failed = int((df["failed_tests"] + df["error_tests"]).sum())
    pass_rate = round((passed / total_tests) * 100.0, 1) if total_tests else 0.0

    return {
        "total_runs": int(len(df)),
        "total_executed_tests": total_tests,
        "total_passed": passed,
        "total_failed": failed,
        "pass_rate_pct": pass_rate,
        "avg_duration": round(float(df["duration_seconds"].mean()), 3),
    }
