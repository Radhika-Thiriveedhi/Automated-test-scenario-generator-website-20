"""Recommender for completely untested or draft-only functions."""

from __future__ import annotations

from typing import Any

from recommendations.priority_calculator import calculate_priority


def recommend_missing_functions(
    functions: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Suggest initial test coverage for functions lacking approved or active tests."""
    by_fn: dict[int, list[dict[str, Any]]] = {}
    for tc in test_cases:
        if tc.get("status") != "rejected" and not tc.get("is_duplicate"):
            by_fn.setdefault(int(tc["function_id"]), []).append(tc)

    recs: list[dict[str, Any]] = []
    for fn in functions:
        if fn.get("name") == "__init__":
            continue
        fn_id = int(fn["id"])
        linked = by_fn.get(fn_id, [])
        if not linked:
            score, label = calculate_priority(
                fn.get("cyclomatic_complexity", 1),
                "missing_test",
                fn.get("exception_count", 0),
            )
            recs.append(
                {
                    "function_id": fn_id,
                    "category": "missing_test",
                    "title": f"Add baseline tests for {fn['qualified_name']}",
                    "description": f"Function '{fn['qualified_name']}' (CC={fn.get('cyclomatic_complexity', 1)}) currently has zero test scenarios.",
                    "suggested_input": "Valid representative parameters",
                    "suggested_expected": f"Verify {fn.get('inferred_return_type', 'return value')}",
                    "priority_score": score,
                    "priority_label": label,
                }
            )
        elif not any(t.get("status") in ("approved", "edited") for t in linked):
            score, label = calculate_priority(
                fn.get("cyclomatic_complexity", 1),
                "missing_test",
                fn.get("exception_count", 0),
            )
            recs.append(
                {
                    "function_id": fn_id,
                    "category": "missing_test",
                    "title": f"Review and approve draft tests for {fn['qualified_name']}",
                    "description": f"{len(linked)} draft scenario(s) exist for '{fn['qualified_name']}', none approved for execution yet.",
                    "suggested_input": linked[0].get("input_display", ""),
                    "suggested_expected": linked[0].get("expected_behavior", ""),
                    "priority_score": max(45, score - 10),
                    "priority_label": label,
                }
            )
    return recs
