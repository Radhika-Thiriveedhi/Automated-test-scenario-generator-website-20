"""Boundary value test scenario generator (K-1, K, K+1, zero, empty)."""

from __future__ import annotations

from typing import Any

from generator.assertion_generator import evaluate_static_outcome, generate_assertion, score_assertion_quality
from generator.positive_test_generator import _format_call
from utils.constants import DEFAULT_VALID_VALUES
from utils.validators import validate_identifier


def generate_boundary_tests(
    func_record: dict[str, Any],
    self_defaults: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Create boundary-value scenarios from AST threshold detections."""
    if func_record["name"] == "__init__":
        return []

    boundaries = func_record.get("boundaries", [])
    if not boundaries:
        return []

    params = [
        p for p in func_record.get("parameters", [])
        if p.get("kind") not in ("self", "cls", "var_positional", "var_keyword", "keyword_only")
    ]
    if not params:
        return []

    param_index = {p["name"]: i for i, p in enumerate(params)}
    base_args = [DEFAULT_VALID_VALUES.get(p.get("inferred_type", "any"), 10) for p in params]

    scenarios: list[dict[str, Any]] = []
    seen_vals: set[tuple[int, str]] = set()

    for binfo in boundaries:
        pname = binfo.get("parameter", "")
        if pname not in param_index:
            continue
        pidx = param_index[pname]
        btype = binfo.get("boundary_type", "numeric_threshold")

        for val in binfo.get("test_values", []):
            key = (pidx, repr(val))
            if key in seen_vals:
                continue
            seen_vals.add(key)

            candidate_val = val
            if btype == "length_threshold" and isinstance(val, int):
                candidate_val = [1] * val if params[pidx].get("inferred_type") == "list" else "x" * val

            args = list(base_args)
            args[pidx] = candidate_val
            outcome = evaluate_static_outcome(func_record, args, {}, self_defaults=self_defaults)
            call_expr = _format_call(func_record, args, {})

            if outcome["resolved"] and outcome["kind"] == "raise":
                assertion = generate_assertion(call_expr, expected_exception=outcome["exception"])
                exp_behavior = f"Raises {outcome['exception']} at boundary {pname}={repr(candidate_val)}"
                exp_val = ""
                exp_exc = outcome["exception"]
            elif outcome["resolved"] and outcome["kind"] == "return":
                assertion = generate_assertion(call_expr, expected_value=outcome["value"], has_exact_value=True)
                exp_behavior = f"Returns {repr(outcome['value'])} at boundary {pname}={repr(candidate_val)}"
                exp_val = repr(outcome["value"])
                exp_exc = ""
            else:
                assertion = generate_assertion(
                    call_expr,
                    has_exact_value=False,
                    inferred_return_type=func_record.get("inferred_return_type", "Any"),
                )
                exp_behavior = f"Boundary check at {pname}={repr(candidate_val)} (review expected result)"
                exp_val = ""
                exp_exc = ""

            slug = validate_identifier(
                f"test_{func_record['name']}_boundary_{pname}_{str(candidate_val).replace('-', 'neg_')}"
            )
            scenarios.append(
                {
                    "title": f"Boundary threshold: {pname} = {repr(candidate_val)}",
                    "test_function_name": slug,
                    "category": "boundary",
                    "input_args": args,
                    "input_kwargs": {},
                    "input_display": ", ".join(repr(a) for a in args),
                    "expected_behavior": exp_behavior,
                    "expected_value": exp_val,
                    "expected_exception": exp_exc,
                    "actual_behavior_note": f"Derived from AST threshold '{binfo.get('source_expression', '')}' at line {binfo.get('line', 1)}.",
                    "assertion_code": assertion,
                    "assertion_quality_score": score_assertion_quality(assertion, exp_val, exp_exc, "boundary"),
                    "priority": "high",
                    "status": "approved" if outcome["resolved"] else "draft",
                    "covered_branches": [],
                    "rationale": f"Smart boundary test for condition '{binfo.get('source_expression', '')}'.",
                }
            )

    return scenarios
