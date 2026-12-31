"""Detector for untested functions, uncovered branches, and boundary/exception gaps."""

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


def detect_missing_tests(
    functions: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    branch_result: dict[str, Any],
) -> list[dict[str, Any]]:
    """Return granular missing test gaps ordered by risk severity."""
    tests_by_fn: dict[int, list[dict[str, Any]]] = {}
    for tc in test_cases:
        if tc.get("status") != "rejected" and not tc.get("is_duplicate"):
            tests_by_fn.setdefault(int(tc["function_id"]), []).append(tc)

    branch_map = {b["function_id"]: b for b in branch_result.get("per_function", [])}
    gaps: list[dict[str, Any]] = []

    for fn in functions:
        if fn.get("name") == "__init__":
            continue
        fn_id = int(fn["id"])
        linked = tests_by_fn.get(fn_id, [])
        categories = {tc.get("category") for tc in linked}

        if not linked:
            gaps.append(
                {
                    "function_id": fn_id,
                    "qualified_name": fn["qualified_name"],
                    "relative_path": fn.get("relative_path", ""),
                    "gap_type": "Untested Function",
                    "severity": "High" if fn.get("cyclomatic_complexity", 1) >= 4 else "Medium",
                    "detail": "Function has 0 generated or approved test scenarios.",
                }
            )
            continue

        binfo = branch_map.get(fn_id)
        if binfo and binfo.get("untested_branches"):
            for ub in binfo["untested_branches"]:
                gaps.append(
                    {
                        "function_id": fn_id,
                        "qualified_name": fn["qualified_name"],
                        "relative_path": fn.get("relative_path", ""),
                        "gap_type": "Uncovered Branch",
                        "severity": "High",
                        "detail": f"Branch {ub.get('branch_id')}: {ub.get('label', ub.get('condition', ''))}",
                    }
                )

        boundaries = _loads(fn.get("boundaries") or fn.get("boundaries_json"))
        if boundaries and "boundary" not in categories:
            gaps.append(
                {
                    "function_id": fn_id,
                    "qualified_name": fn["qualified_name"],
                    "relative_path": fn.get("relative_path", ""),
                    "gap_type": "Missing Boundary Test",
                    "severity": "Medium",
                    "detail": f"{len(boundaries)} threshold condition(s) lack boundary-value cases.",
                }
            )

        exceptions = _loads(fn.get("exceptions") or fn.get("exceptions_json"))
        if exceptions and "exception" not in categories:
            gaps.append(
                {
                    "function_id": fn_id,
                    "qualified_name": fn["qualified_name"],
                    "relative_path": fn.get("relative_path", ""),
                    "gap_type": "Missing Exception Test",
                    "severity": "High",
                    "detail": f"Explicit raise or runtime hazard ({exceptions[0].get('exception_type', 'Exception')}) lacks pytest.raises test.",
                }
            )

    return gaps
