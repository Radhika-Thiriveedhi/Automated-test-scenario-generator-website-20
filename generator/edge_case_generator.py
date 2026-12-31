"""Edge-case scenario generator for loops, boolean toggles, whitespace, and extremes."""

from __future__ import annotations

from typing import Any

from generator.assertion_generator import evaluate_static_outcome, generate_assertion, score_assertion_quality
from generator.positive_test_generator import _format_call
from utils.constants import DEFAULT_VALID_VALUES
from utils.validators import validate_identifier


def generate_edge_cases(
    func_record: dict[str, Any],
    self_defaults: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Generate edge cases for collections, boolean flags, whitespace strings, and zero."""
    if func_record["name"] == "__init__":
        return []

    params = [
        p for p in func_record.get("parameters", [])
        if p.get("kind") not in ("self", "cls", "var_positional", "var_keyword")
    ]
    if not params:
        return []

    pos_params = [p for p in params if p.get("kind") != "keyword_only"]
    base_args = [DEFAULT_VALID_VALUES.get(p.get("inferred_type", "any"), 10) for p in pos_params]
    scenarios: list[dict[str, Any]] = []

    for idx, p in enumerate(pos_params):
        ptype = p.get("inferred_type", "any")
        edge_candidates: list[tuple[str, Any]] = []

        if ptype == "list":
            edge_candidates.append(("single_item", [42]))
            edge_candidates.append(("duplicate_items", [10, 10, 10]))
        elif ptype == "str":
            edge_candidates.append(("whitespace_string", "   "))
        elif ptype == "bool":
            edge_candidates.append(("boolean_false", False))
        elif ptype in ("int", "float") and idx == 0 and func_record.get("loop_count", 0) > 0:
            edge_candidates.append(("zero_loop", 0))

        for label, edge_val in edge_candidates[:1]:
            args = list(base_args)
            args[idx] = edge_val
            outcome = evaluate_static_outcome(func_record, args, {}, self_defaults=self_defaults)
            call_expr = _format_call(func_record, args, {})

            if outcome["resolved"] and outcome["kind"] == "raise":
                assertion = generate_assertion(call_expr, expected_exception=outcome["exception"])
                exp_behavior = f"Raises {outcome['exception']} on edge case ({label})"
                exp_val = ""
                exp_exc = outcome["exception"]
            elif outcome["resolved"] and outcome["kind"] == "return":
                assertion = generate_assertion(call_expr, expected_value=outcome["value"], has_exact_value=True)
                exp_behavior = f"Returns {repr(outcome['value'])} on edge case ({label})"
                exp_val = repr(outcome["value"])
                exp_exc = ""
            else:
                assertion = generate_assertion(
                    call_expr,
                    has_exact_value=False,
                    inferred_return_type=func_record.get("inferred_return_type", "Any"),
                )
                exp_behavior = f"Edge case '{label}' for {p['name']} (review expected result)"
                exp_val = ""
                exp_exc = ""

            scenarios.append(
                {
                    "title": f"Edge case ({label}): {p['name']} = {repr(edge_val)}",
                    "test_function_name": validate_identifier(f"test_{func_record['name']}_edge_{label}_{p['name']}"),
                    "category": "edge",
                    "input_args": args,
                    "input_kwargs": {},
                    "input_display": ", ".join(repr(a) for a in args),
                    "expected_behavior": exp_behavior,
                    "expected_value": exp_val,
                    "expected_exception": exp_exc,
                    "actual_behavior_note": "Edge-case probe for cardinality, whitespace, or flag flip.",
                    "assertion_code": assertion,
                    "assertion_quality_score": score_assertion_quality(assertion, exp_val, exp_exc, "edge"),
                    "priority": "low",
                    "status": "approved" if outcome["resolved"] else "draft",
                    "covered_branches": [],
                    "rationale": f"Probes edge behavior ({label}) on parameter '{p['name']}'.",
                }
            )
        if scenarios:
            break

    return scenarios
