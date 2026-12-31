"""Branch-level coverage analyzer mapping AST branches to test scenarios."""

from __future__ import annotations

import json
from typing import Any


def _loads(raw: Any) -> list[Any]:
    if isinstance(raw, list):
        return raw
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except Exception:
            return []
    return []


def compute_branch_coverage(
    functions: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute AST branch coverage from mapped test scenarios per function."""
    testable = [fn for fn in functions if fn.get("name") != "__init__"]
    tests_by_fn: dict[int, list[dict[str, Any]]] = {}
    for tc in test_cases:
        if tc.get("status") == "rejected" or tc.get("is_duplicate"):
            continue
        tests_by_fn.setdefault(int(tc["function_id"]), []).append(tc)

    total_branches = 0
    covered_branches = 0
    details: list[dict[str, Any]] = []

    for fn in testable:
        fn_id = int(fn["id"])
        branches = _loads(fn.get("branches") or fn.get("branches_json"))
        if not branches:
            branches = [{"branch_id": "B1", "label": "default path", "condition": "default"}]

        covered_ids: set[str] = set()
        linked = tests_by_fn.get(fn_id, [])
        for tc in linked:
            covered_ids.update(_loads(tc.get("covered_branches") or tc.get("covered_branches_json")))

        # Non-exception functions with at least one positive test cover B1 by default if empty
        if not covered_ids and any(tc.get("category") == "positive" for tc in linked):
            covered_ids.add(branches[0].get("branch_id", "B1"))

        fn_total = len(branches)
        fn_covered = min(fn_total, sum(1 for b in branches if b.get("branch_id") in covered_ids))
        total_branches += fn_total
        covered_branches += fn_covered

        untested = [b for b in branches if b.get("branch_id") not in covered_ids]
        details.append(
            {
                "function_id": fn_id,
                "qualified_name": fn["qualified_name"],
                "relative_path": fn.get("relative_path", ""),
                "total_branches": fn_total,
                "covered_branches": fn_covered,
                "branch_pct": round((fn_covered / fn_total) * 100.0, 1) if fn_total else 100.0,
                "untested_branches": untested,
                "all_branches": branches,
                "covered_ids": sorted(covered_ids),
            }
        )

    pct = round((covered_branches / total_branches) * 100.0, 1) if total_branches else 100.0
    return {
        "total_branches": total_branches,
        "covered_branches": covered_branches,
        "branch_coverage_pct": pct,
        "per_function": details,
    }
