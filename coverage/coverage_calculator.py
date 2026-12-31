"""Pandas-backed overall coverage score calculator."""

from __future__ import annotations

from typing import Any

import pandas as pd


def calculate_overall_coverage(
    fn_cov: dict[str, Any],
    branch_cov: dict[str, Any],
    line_cov: dict[str, Any],
) -> dict[str, Any]:
    """Blend function, branch, and line coverage into a weighted quality score and file summary."""
    fn_pct = float(fn_cov.get("function_coverage_pct", 0.0))
    br_pct = float(branch_cov.get("branch_coverage_pct", 0.0))
    ln_pct = float(line_cov.get("line_coverage_pct", 0.0))

    overall = round((0.40 * fn_pct) + (0.40 * br_pct) + (0.20 * ln_pct), 1)

    per_fn_rows = fn_cov.get("per_function", [])
    file_breakdown: list[dict[str, Any]] = []
    if per_fn_rows:
        df = pd.DataFrame(per_fn_rows)
        grouped = df.groupby("relative_path", as_index=False).agg(
            functions=("function_id", "count"),
            tested=("covered", "sum"),
            total_tests=("total_tests", "sum"),
            avg_complexity=("complexity", "mean"),
        )
        for _, row in grouped.iterrows():
            fcount = int(row["functions"])
            tcount = int(row["tested"])
            file_breakdown.append(
                {
                    "relative_path": str(row["relative_path"]),
                    "functions": fcount,
                    "tested": tcount,
                    "coverage_pct": round((tcount / fcount) * 100.0, 1) if fcount else 0.0,
                    "total_tests": int(row["total_tests"]),
                    "avg_complexity": round(float(row["avg_complexity"]), 2),
                }
            )

    return {
        "overall_score": overall,
        "file_breakdown": file_breakdown,
    }
