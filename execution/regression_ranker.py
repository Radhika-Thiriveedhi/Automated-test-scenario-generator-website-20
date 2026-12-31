"""Regression suite prioritization engine for TestForge QA execution planning."""

from __future__ import annotations

from typing import Any

from utils.helpers import loads_json


def compute_function_regression_priority(
    fn: dict[str, Any],
    linked_cases: list[dict[str, Any]],
) -> dict[str, Any]:
    """Score regression risk from complexity, exception hazards, and missing approved tests."""
    active = [c for c in linked_cases if c.get("status") != "rejected" and not c.get("is_duplicate")]
    approved = [c for c in active if c.get("status") in ("approved", "edited")]
    complexity = int(fn.get("cyclomatic_complexity", 1) or 1)
    exceptions = loads_json(fn.get("exceptions") or fn.get("exceptions_json"))
    branches = loads_json(fn.get("branches") or fn.get("branches_json"))

    score = complexity * 8 + len(exceptions) * 12 + len(branches) * 4
    if not approved:
        score += 20
    if not active:
        score += 15

    tier = "Tier-1 Immediate" if score >= 55 else ("Tier-2 Elevated" if score >= 30 else "Tier-3 Standard")
    return {
        "function_id": fn.get("id"),
        "qualified_name": fn.get("qualified_name", fn.get("name", "")),
        "priority_score": score,
        "regression_tier": tier,
        "approved_scenarios": len(approved),
        "total_scenarios": len(active),
    }
