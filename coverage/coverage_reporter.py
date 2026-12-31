"""Coverage report payload builder for dashboards and Chart.js visualizations."""

from __future__ import annotations

from typing import Any


def build_coverage_report_payload(
    fn_cov: dict[str, Any],
    branch_cov: dict[str, Any],
    line_cov: dict[str, Any],
    overall_cov: dict[str, Any],
    missing_gaps: list[dict[str, Any]],
) -> dict[str, Any]:
    """Assemble full coverage payload for database persistence and frontend rendering."""
    return {
        "total_functions": fn_cov["total_functions"],
        "tested_functions": fn_cov["tested_functions"],
        "function_coverage_pct": fn_cov["function_coverage_pct"],
        "total_branches": branch_cov["total_branches"],
        "covered_branches": branch_cov["covered_branches"],
        "branch_coverage_pct": branch_cov["branch_coverage_pct"],
        "total_lines": line_cov["total_lines"],
        "covered_lines": line_cov["covered_lines"],
        "line_coverage_pct": line_cov["line_coverage_pct"],
        "overall_score": overall_cov["overall_score"],
        "details": {
            "measurement_mode": line_cov.get("measurement_mode", "static_estimate"),
            "file_breakdown": overall_cov.get("file_breakdown", []),
            "per_function": fn_cov.get("per_function", []),
            "branch_details": branch_cov.get("per_function", []),
            "missing_gaps": missing_gaps,
        },
    }
