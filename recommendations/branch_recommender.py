"""Recommender for uncovered conditional execution branches."""

from __future__ import annotations

from typing import Any

from recommendations.priority_calculator import calculate_priority


def recommend_for_branches(
    functions: list[dict[str, Any]],
    branch_coverage: dict[str, Any],
) -> list[dict[str, Any]]:
    """Suggest targeted inputs for branches not yet covered by existing test scenarios."""
    fn_map = {int(fn["id"]): fn for fn in functions}
    recs: list[dict[str, Any]] = []

    for bdetail in branch_coverage.get("per_function", []):
        fn = fn_map.get(int(bdetail["function_id"]), {})
        for ub in bdetail.get("untested_branches", []):
            score, label = calculate_priority(
                fn.get("cyclomatic_complexity", 1),
                "untested_branch",
                fn.get("exception_count", 0),
            )
            recs.append(
                {
                    "function_id": bdetail["function_id"],
                    "category": "untested_branch",
                    "title": f"Cover branch {ub.get('branch_id')} in {bdetail['qualified_name']}",
                    "description": f"Execution branch '{ub.get('label', ub.get('condition', ''))}' is not covered by any scenario.",
                    "suggested_input": f"Input satisfying: {ub.get('condition', 'branch condition')}",
                    "suggested_expected": f"{ub.get('outcome_type', 'return')} {ub.get('outcome_expr', '')}".strip(),
                    "priority_score": score,
                    "priority_label": label,
                }
            )
    return recs
