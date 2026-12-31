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
