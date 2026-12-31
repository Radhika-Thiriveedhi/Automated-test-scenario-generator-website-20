"""Line coverage calculator blending dynamic coverage.py measurements with static estimates."""

from __future__ import annotations

from typing import Any


def compute_line_coverage(
    functions: list[dict[str, Any]],
    branch_result: dict[str, Any],
    dynamic_coverage: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute line coverage from real Pytest execution if available, else branch-proportional estimate."""
    if dynamic_coverage and dynamic_coverage.get("total_lines", 0) > 0:
        total_lines = int(dynamic_coverage["total_lines"])
        covered_lines = int(dynamic_coverage["covered_lines"])
        pct = round((covered_lines / total_lines) * 100.0, 1)
        return {
            "total_lines": total_lines,
            "covered_lines": covered_lines,
            "line_coverage_pct": pct,
            "measurement_mode": "dynamic_pytest_cov",
        }

    testable = [fn for fn in functions if fn.get("name") != "__init__"]
    branch_map = {b["function_id"]: b for b in branch_result.get("per_function", [])}

    total_lines = 0
    estimated_covered = 0

    for fn in testable:
        loc = max(1, int(fn.get("loc", 1)))
        total_lines += loc
        binfo = branch_map.get(int(fn["id"]))
        if binfo and binfo["total_branches"] > 0:
            ratio = binfo["covered_branches"] / binfo["total_branches"]
            estimated_covered += int(round(loc * ratio))

    pct = round((estimated_covered / total_lines) * 100.0, 1) if total_lines else 100.0
    return {
        "total_lines": total_lines,
        "covered_lines": estimated_covered,
        "line_coverage_pct": pct,
        "measurement_mode": "static_estimate",
    }
