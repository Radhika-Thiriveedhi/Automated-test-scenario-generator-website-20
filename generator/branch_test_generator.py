"""Targeted branch-completion test scenario generator."""

from __future__ import annotations

from typing import Any

from generator._scenario_utils import build_evaluated_assertion, extract_generator_params, format_input_display
from generator.positive_test_generator import _pick_branch_value
from utils.validators import validate_identifier


def generate_branch_tests(
    func_record: dict[str, Any],
    already_covered_branches: set[str],
    self_defaults: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Generate targeted test scenarios for execution branches not yet covered."""
    if func_record["name"] == "__init__":
        return []

    params = extract_generator_params(func_record, include_keyword_only=True)
    scenarios: list[dict[str, Any]] = []

    for branch in func_record.get("branches", []):
        bid = branch.get("branch_id", "")
        if not bid or bid in already_covered_branches:
            continue

        guards_text = " and ".join(branch.get("active_guards") or [branch.get("condition", "")])
        args: list[Any] = []
        kwargs: dict[str, Any] = {}

        for p in params:
            val = _pick_branch_value(p["name"], p.get("inferred_type", "any"), guards_text)
            if p.get("kind") == "keyword_only":
                kwargs[p["name"]] = val
            else:
                args.append(val)

        eval_info = build_evaluated_assertion(
            func_record,
            args,
            kwargs,
            self_defaults,
            lambda exc: f"Raises {exc} on branch {bid}",
            lambda val: f"Returns {repr(val)} on branch {bid}",
            f"Covers branch {bid} ({branch.get('label', '')})",
            "branch",
        )

        scenarios.append(
            {
                "title": f"Branch coverage {bid}: {branch.get('label', branch.get('condition', ''))}",
                "test_function_name": validate_identifier(f"test_{func_record['name']}_branch_{bid.lower()}"),
                "category": "branch",
                "input_args": args,
                "input_kwargs": kwargs,
                "input_display": format_input_display(args, kwargs),
                "expected_behavior": eval_info["expected_behavior"],
                "expected_value": eval_info["expected_value"],
                "expected_exception": eval_info["expected_exception"],
                "actual_behavior_note": "Generated specifically to close branch coverage gap.",
                "assertion_code": eval_info["assertion_code"],
                "assertion_quality_score": eval_info["assertion_quality_score"],
                "priority": "high" if branch.get("kind") in ("if", "elif", "except") else "medium",
                "status": "approved" if eval_info["resolved"] else "draft",
                "covered_branches": [bid],
                "rationale": f"Ensures branch {bid} ({branch.get('condition', '')}) is exercised.",
            }
        )

    return scenarios
