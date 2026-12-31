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


def rank_project_regression_queue(
    project: dict[str, Any],
    functions: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    executions: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Produce ordered regression test queue and project release-risk grade."""
    by_fn: dict[int, list[dict[str, Any]]] = {}
    for tc in test_cases:
        by_fn.setdefault(int(tc["function_id"]), []).append(tc)

    ranked = [
        compute_function_regression_priority(fn, by_fn.get(int(fn["id"]), []))
        for fn in functions
        if fn.get("name") != "__init__"
    ]
    ranked.sort(key=lambda item: (-item["priority_score"], item["qualified_name"]))
    tier1 = sum(1 for r in ranked if r["regression_tier"] == "Tier-1 Immediate")
    tier2 = sum(1 for r in ranked if r["regression_tier"] == "Tier-2 Elevated")
    failed_runs = sum(1 for ex in (executions or []) if int(ex.get("failed_tests", 0)) > 0)
    grade = "Grade C" if (tier1 >= 3 or failed_runs > 0) else ("Grade B" if (tier1 >= 1 or tier2 >= 2) else "Grade A")

    return {
        "project_id": project["id"],
        "project_name": project["name"],
        "function_count": len(ranked),
        "tier1_count": tier1,
        "tier2_count": tier2,
        "failed_execution_runs": failed_runs,
        "regression_grade": grade,
        "top_targets": ranked[:5],
        "queue": ranked,
    }


def rollup_portfolio_regression_queue(queues: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize portfolio regression pressure ordered by highest Tier-1 count first."""
    ordered = sorted(queues, key=lambda q: (-q["tier1_count"], -q["failed_execution_runs"], q["project_name"]))
    total_tier1 = sum(q["tier1_count"] for q in ordered)
    headline = f"{len(ordered)} project(s) ranked; {total_tier1} Tier-1 Immediate hotspot(s)" if ordered else "No projects ranked yet."
    return {
        "project_count": len(ordered),
        "total_tier1_hotspots": total_tier1,
        "headline": headline,
        "projects": ordered,
    }
