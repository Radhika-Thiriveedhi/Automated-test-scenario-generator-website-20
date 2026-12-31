"""Coordinates scenario generation, duplicate detection, and test prioritization."""

from __future__ import annotations

from typing import Any

from generator.boundary_test_generator import generate_boundary_tests
from generator.branch_test_generator import generate_branch_tests
from generator.edge_case_generator import generate_edge_cases
from generator.exception_test_generator import generate_exception_tests
from generator.negative_test_generator import generate_negative_tests
from generator.positive_test_generator import generate_positive_tests
from utils.validators import validate_identifier


class TestScenarioGenerator:
    """Orchestrates positive, negative, boundary, exception, branch, and edge scenarios."""

    __test__ = False

    def generate_for_function(
        self,
        func_record: dict[str, Any],
        self_defaults: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Generate prioritized and duplicate-annotated scenarios for one analyzed function."""
        if func_record["name"] == "__init__":
            return []

        raw_scenarios: list[dict[str, Any]] = []
        raw_scenarios.extend(generate_positive_tests(func_record, self_defaults=self_defaults))
        raw_scenarios.extend(generate_boundary_tests(func_record, self_defaults=self_defaults))
        raw_scenarios.extend(generate_exception_tests(func_record, self_defaults=self_defaults))

        covered_branches: set[str] = set()
        for sc in raw_scenarios:
            covered_branches.update(sc.get("covered_branches", []))

        raw_scenarios.extend(
            generate_branch_tests(func_record, covered_branches, self_defaults=self_defaults)
        )
        raw_scenarios.extend(generate_negative_tests(func_record, self_defaults=self_defaults))
        raw_scenarios.extend(generate_edge_cases(func_record, self_defaults=self_defaults))

        # Elevate priority for complex / high-risk functions
        high_risk = func_record.get("cyclomatic_complexity", 1) >= 6 or func_record.get("risk_level") in (
            "High",
            "Critical",
        )

        # Duplicate Test Detection & unique Pytest function naming
        seen_signatures: dict[str, int] = {}
        used_names: dict[str, int] = {}
        final_scenarios: list[dict[str, Any]] = []

        for idx, sc in enumerate(raw_scenarios):
            sig = f"{func_record['qualified_name']}::{repr(sc.get('input_args', []))}::{repr(sc.get('input_kwargs', {}))}"
            is_dup = sig in seen_signatures
            if not is_dup:
                seen_signatures[sig] = idx

            base_name = validate_identifier(sc["test_function_name"])
            count = used_names.get(base_name, 0) + 1
            used_names[base_name] = count
            unique_name = base_name if count == 1 else f"{base_name}_{count}"

            priority = sc.get("priority", "medium")
            if high_risk and priority == "medium":
                priority = "high"

            final_scenarios.append(
                {
                    **sc,
                    "test_function_name": unique_name,
                    "priority": priority,
                    "is_duplicate": is_dup,
                }
            )

        return final_scenarios
