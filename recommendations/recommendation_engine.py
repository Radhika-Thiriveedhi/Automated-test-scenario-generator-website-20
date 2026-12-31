"""Coordinator for ranked test-gap and quality improvement recommendations."""

from __future__ import annotations

from typing import Any

from recommendations.branch_recommender import recommend_for_branches
from recommendations.edge_case_recommender import recommend_edge_and_quality
from recommendations.missing_test_recommender import recommend_missing_functions


class RecommendationEngine:
    """Generates deduplicated, priority-sorted test recommendations for a project."""

    def generate(
        self,
        functions: list[dict[str, Any]],
        test_cases: list[dict[str, Any]],
        coverage_payload: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Combine missing function, branch, boundary, exception, and quality recommendations."""
        raw: list[dict[str, Any]] = []
        raw.extend(recommend_missing_functions(functions, test_cases))

        branch_cov = {
            "per_function": coverage_payload.get("details", {}).get("branch_details", [])
        }
        raw.extend(recommend_for_branches(functions, branch_cov))
        raw.extend(recommend_edge_and_quality(functions, test_cases))

        seen_titles: set[str] = set()
        unique: list[dict[str, Any]] = []
        for item in sorted(raw, key=lambda r: r["priority_score"], reverse=True):
            if item["title"] in seen_titles:
                continue
            seen_titles.add(item["title"])
            unique.append(item)
        return unique
