"""Mutation readiness scoring for generated test scenarios across AST operators."""

from __future__ import annotations

from typing import Any

from utils.helpers import loads_json


def score_function_mutation_defense(
    fn: dict[str, Any],
    linked_cases: list[dict[str, Any]],
) -> dict[str, Any]:
    """Estimate mutant-kill readiness for a single function from its test scenario mix."""
    active = [c for c in linked_cases if c.get("status") != "rejected" and not c.get("is_duplicate")]
    cats = {str(c.get("category", "")) for c in active}
    boundaries = loads_json(fn.get("boundaries") or fn.get("boundaries_json"))
    exceptions = loads_json(fn.get("exceptions") or fn.get("exceptions_json"))
    branches = loads_json(fn.get("branches") or fn.get("branches_json"))

    possible = 1 + (1 if boundaries else 0) + (1 if exceptions else 0) + (1 if len(branches) >= 2 else 0)
    killed_proxies = 1 if active else 0
    if boundaries and "boundary" in cats:
        killed_proxies += 1
    if exceptions and "exception" in cats:
        killed_proxies += 1
    if len(branches) >= 2 and ("branch" in cats or len(active) >= len(branches)):
        killed_proxies += 1

    score = round((killed_proxies / possible) * 100.0, 1) if possible else 100.0
    avg_q = round(sum(int(c.get("assertion_quality_score", 0) or 0) for c in active) / len(active), 1) if active else 0.0
    return {
        "function_id": fn.get("id"),
        "qualified_name": fn.get("qualified_name", fn.get("name", "")),
        "mutation_defense_pct": score,
        "avg_assertion_quality": avg_q,
        "scenario_count": len(active),
        "categories_covered": sorted(cats),
    }


def score_project_mutation_readiness(
    project: dict[str, Any],
    functions: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute overall mutation readiness score and tier for a TestForge project."""
    by_fn: dict[int, list[dict[str, Any]]] = {}
    for tc in test_cases:
        by_fn.setdefault(int(tc["function_id"]), []).append(tc)

    testable = [f for f in functions if f.get("name") != "__init__"]
    fn_scores = [score_function_mutation_defense(fn, by_fn.get(int(fn["id"]), [])) for fn in testable]
    avg_defense = round(sum(s["mutation_defense_pct"] for s in fn_scores) / len(fn_scores), 1) if fn_scores else 0.0
    tier = "Strong" if avg_defense >= 80.0 else ("Moderate" if avg_defense >= 55.0 else "Weak")
    weakest = sorted(fn_scores, key=lambda item: (item["mutation_defense_pct"], item["qualified_name"]))[:5]
    return {
        "project_id": project["id"],
        "project_name": project["name"],
        "function_count": len(fn_scores),
        "mutation_readiness_pct": avg_defense,
        "resilience_tier": tier,
        "weakest_functions": weakest,
        "functions": fn_scores,
    }


def rollup_portfolio_mutation_readiness(reports: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate project mutation readiness scores ordered from weakest to strongest."""
    ordered = sorted(reports, key=lambda r: (r["mutation_readiness_pct"], r["project_name"]))
    avg_pct = round(sum(r["mutation_readiness_pct"] for r in ordered) / len(ordered), 1) if ordered else 0.0
    weak_count = sum(1 for r in ordered if r["resilience_tier"] == "Weak")
    return {
        "project_count": len(ordered),
        "average_mutation_readiness_pct": avg_pct,
        "weak_project_count": weak_count,
        "headline": f"{len(ordered)} project(s) scored; average mutation defense {avg_pct}%",
        "projects": ordered,
    }
