"""Function-level test scenario and execution coverage calculator."""

from __future__ import annotations

import json
from typing import Any


def index_active_test_cases(
    functions: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[int, list[dict[str, Any]]]]:
    """Return non-constructor functions paired with active non-duplicate test cases per function."""
    testable = [fn for fn in functions if fn.get("name") != "__init__"]
    tests_by_fn: dict[int, list[dict[str, Any]]] = {}
    for tc in test_cases:
        if tc.get("status") == "rejected" or tc.get("is_duplicate"):
            continue
        tests_by_fn.setdefault(int(tc["function_id"]), []).append(tc)
    return testable, tests_by_fn


def compute_function_coverage(
    functions: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
) -> dict[str, Any]:
    """Identify tested vs untested non-constructor functions across a project."""
    testable, tests_by_fn = index_active_test_cases(functions, test_cases)

    per_function: list[dict[str, Any]] = []
    tested_count = 0

    for fn in testable:
        fn_id = int(fn["id"])
        linked = tests_by_fn.get(fn_id, [])
        approved = [t for t in linked if t.get("status") in ("approved", "edited")]
        is_tested = len(linked) > 0
        if is_tested:
            tested_count += 1

        per_function.append(
            {
                "function_id": fn_id,
                "qualified_name": fn["qualified_name"],
                "relative_path": fn.get("relative_path", ""),
                "complexity": fn.get("cyclomatic_complexity", 1),
                "total_tests": len(linked),
                "approved_tests": len(approved),
                "covered": is_tested,
                "status_label": "Covered" if approved else ("Draft Only" if linked else "Untested"),
            }
        )

    total = len(testable)
    pct = round((tested_count / total) * 100.0, 1) if total else 100.0
    return {
        "total_functions": total,
        "tested_functions": tested_count,
        "function_coverage_pct": pct,
        "per_function": per_function,
    }
