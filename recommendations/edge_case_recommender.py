"""Recommender for boundary gaps, exception tests, complexity risks, and weak assertions."""

from __future__ import annotations

import json
from typing import Any

from recommendations.priority_calculator import calculate_priority


def _loads(raw: Any) -> list[Any]:
    if isinstance(raw, list):
        return raw
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except Exception:
            return []
    return []


def recommend_edge_and_quality(
    functions: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Identify missing boundary/exception cases, weak assertions, and complexity hotspots."""
    tests_by_fn: dict[int, list[dict[str, Any]]] = {}
    for tc in test_cases:
        if tc.get("status") != "rejected":
            tests_by_fn.setdefault(int(tc["function_id"]), []).append(tc)

    recs: list[dict[str, Any]] = []

    for fn in functions:
        if fn.get("name") == "__init__":
            continue
        fn_id = int(fn["id"])
        linked = tests_by_fn.get(fn_id, [])
        cats = {t.get("category") for t in linked}

        boundaries = _loads(fn.get("boundaries") or fn.get("boundaries_json"))
        if boundaries and "boundary" not in cats:
            score, label = calculate_priority(fn.get("cyclomatic_complexity", 1), "boundary_gap")
            vals = boundaries[0].get("test_values", [])
            recs.append(
                {
                    "function_id": fn_id,
                    "category": "boundary_gap",
                    "title": f"Add threshold boundary values for {fn['qualified_name']}",
                    "description": f"Condition '{boundaries[0].get('source_expression', '')}' has untested boundary thresholds.",
                    "suggested_input": ", ".join(str(v) for v in vals[:3]),
                    "suggested_expected": "Verify exact threshold transitions (K-1, K, K+1)",
                    "priority_score": score,
                    "priority_label": label,
                }
            )

        exceptions = _loads(fn.get("exceptions") or fn.get("exceptions_json"))
        if exceptions and "exception" not in cats:
            score, label = calculate_priority(
                fn.get("cyclomatic_complexity", 1),
                "exception_gap",
                len(exceptions),
            )
            recs.append(
                {
                    "function_id": fn_id,
                    "category": "exception_gap",
                    "title": f"Verify {exceptions[0].get('exception_type', 'Exception')} guard in {fn['qualified_name']}",
                    "description": exceptions[0].get("detail", "Exception path lacks negative pytest.raises check."),
                    "suggested_input": exceptions[0].get("trigger_hint", "Invalid boundary input"),
                    "suggested_expected": f"Raises {exceptions[0].get('exception_type', 'Exception')}",
                    "priority_score": score,
                    "priority_label": label,
                }
            )

        if fn.get("cyclomatic_complexity", 1) >= 6:
            score, label = calculate_priority(fn.get("cyclomatic_complexity", 1), "complexity_risk")
            recs.append(
                {
                    "function_id": fn_id,
                    "category": "complexity_risk",
                    "title": f"High complexity hotspot: {fn['qualified_name']} (CC={fn['cyclomatic_complexity']})",
                    "description": f"Radon complexity rank {fn.get('complexity_rank', 'B')} indicates {fn.get('branch_count', 1)} paths; ensure all path combinations are approved.",
                    "suggested_input": "Pairwise combinations across all conditional parameters",
                    "suggested_expected": "Deterministic output verified per branch",
                    "priority_score": score,
                    "priority_label": label,
                }
            )

    # Weak assertion detection (Test Quality Analyzer)
    for tc in test_cases:
        if tc.get("status") == "rejected" or tc.get("is_duplicate"):
            continue
        if int(tc.get("assertion_quality_score", 80)) < 60:
            recs.append(
                {
                    "function_id": tc["function_id"],
                    "category": "weak_assertion",
                    "title": f"Strengthen weak assertion in '{tc['test_function_name']}'",
                    "description": f"Current assertion uses generic check (quality {tc['assertion_quality_score']}/100). Replace with exact equality or pytest.raises.",
                    "suggested_input": tc.get("input_display", ""),
                    "suggested_expected": "Exact expected return value or exception type",
                    "priority_score": 58,
                    "priority_label": "medium",
                }
            )

    return recs
