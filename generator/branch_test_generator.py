"""Targeted branch-completion test scenario generator."""

from __future__ import annotations

from typing import Any

from generator.assertion_generator import evaluate_static_outcome, generate_assertion, score_assertion_quality
from generator.positive_test_generator import _format_call, _pick_branch_value
from utils.validators import validate_identifier


def generate_branch_tests(
    func_record: dict[str, Any],
    already_covered_branches: set[str],
    self_defaults: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Generate targeted test scenarios for execution branches not yet covered."""
    if func_record["name"] == "__init__":
        return []

    params = [
        p for p in func_record.get("parameters", [])
        if p.get("kind") not in ("self", "cls", "var_positional", "var_keyword")
    ]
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

        outcome = evaluate_static_outcome(func_record, args, kwargs, self_defaults=self_defaults)
        call_expr = _format_call(func_record, args, kwargs)

        if outcome["resolved"] and outcome["kind"] == "raise":
            assertion = generate_assertion(call_expr, expected_exception=outcome["exception"])
            exp_behavior = f"Raises {outcome['exception']} on branch {bid}"
            exp_val = ""
            exp_exc = outcome["exception"]
        elif outcome["resolved"] and outcome["kind"] == "return":
            assertion = generate_assertion(call_expr, expected_value=outcome["value"], has_exact_value=True)
            exp_behavior = f"Returns {repr(outcome['value'])} on branch {bid}"
            exp_val = repr(outcome["value"])
            exp_exc = ""
        else:
            assertion = generate_assertion(
                call_expr,
                has_exact_value=False,
                inferred_return_type=func_record.get("inferred_return_type", "Any"),
            )
            exp_behavior = f"Covers branch {bid} ({branch.get('label', '')})"
            exp_val = ""
            exp_exc = ""

        scenarios.append(
            {
                "title": f"Branch coverage {bid}: {branch.get('label', branch.get('condition', ''))}",
                "test_function_name": validate_identifier(f"test_{func_record['name']}_branch_{bid.lower()}"),
                "category": "branch",
                "input_args": args,
                "input_kwargs": kwargs,
                "input_display": ", ".join([repr(a) for a in args] + [f"{k}={repr(v)}" for k, v in kwargs.items()]) or "()",
                "expected_behavior": exp_behavior,
                "expected_value": exp_val,
                "expected_exception": exp_exc,
                "actual_behavior_note": "Generated specifically to close branch coverage gap.",
                "assertion_code": assertion,
                "assertion_quality_score": score_assertion_quality(assertion, exp_val, exp_exc, "branch"),
                "priority": "high" if branch.get("kind") in ("if", "elif", "except") else "medium",
                "status": "approved" if outcome["resolved"] else "draft",
                "covered_branches": [bid],
                "rationale": f"Ensures branch {bid} ({branch.get('condition', '')}) is exercised.",
            }
        )

    return scenarios
