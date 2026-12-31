"""Negative (invalid domain and invalid type) test scenario generator."""

from __future__ import annotations

from typing import Any

from generator.assertion_generator import evaluate_static_outcome, generate_assertion, score_assertion_quality
from generator.positive_test_generator import _format_call
from utils.constants import DEFAULT_INVALID_VALUES, DEFAULT_VALID_VALUES
from utils.validators import validate_identifier


def generate_negative_tests(
    func_record: dict[str, Any],
    self_defaults: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Generate negative input scenarios (invalid domain values and wrong-type probes)."""
    if func_record["name"] == "__init__":
        return []

    params = [p for p in func_record.get("parameters", []) if p.get("kind") not in ("self", "cls", "var_positional", "var_keyword")]
    if not params:
        return []

    base_args = [
        DEFAULT_VALID_VALUES.get(p.get("inferred_type", "any"), 10)
        for p in params
        if p.get("kind") != "keyword_only"
    ]
    scenarios: list[dict[str, Any]] = []

    for idx, p in enumerate(params):
        if p.get("kind") == "keyword_only":
            continue
        pname = p["name"]
        ptype = p.get("inferred_type", "any")

        # 1. Domain negative probe (e.g., negative integer/float or empty string/list)
        if ptype in ("int", "float"):
            neg_args = list(base_args)
            neg_args[idx] = -1
            outcome = evaluate_static_outcome(func_record, neg_args, {}, self_defaults=self_defaults)
            call_expr = _format_call(func_record, neg_args, {})
            if outcome["resolved"] and outcome["kind"] == "raise":
                assertion = generate_assertion(call_expr, expected_exception=outcome["exception"])
                exp_behavior = f"Raises {outcome['exception']} on negative {pname}"
                exp_val = ""
                exp_exc = outcome["exception"]
                note = outcome.get("note", "Triggered explicit negative domain guard.")
            elif outcome["resolved"] and outcome["kind"] == "return":
                assertion = generate_assertion(call_expr, expected_value=outcome["value"], has_exact_value=True)
                exp_behavior = f"Returns {repr(outcome['value'])} for negative {pname}"
                exp_val = repr(outcome["value"])
                exp_exc = ""
                note = "Function handles negative value gracefully by returning sentinel."
            else:
                assertion = generate_assertion(call_expr, expected_exception="ValueError")
                exp_behavior = f"Negative {pname} rejected or flagged (verify expected behavior)"
                exp_val = ""
                exp_exc = "ValueError"
                note = "Suggested negative domain probe; review expected behavior before execution."

            scenarios.append(
                {
                    "title": f"Negative domain value for '{pname}' (-1)",
                    "test_function_name": validate_identifier(f"test_{func_record['name']}_negative_{pname}"),
                    "category": "negative",
                    "input_args": neg_args,
                    "input_kwargs": {},
                    "input_display": ", ".join(repr(a) for a in neg_args),
                    "expected_behavior": exp_behavior,
                    "expected_value": exp_val,
                    "expected_exception": exp_exc,
                    "actual_behavior_note": note,
                    "assertion_code": assertion,
                    "assertion_quality_score": score_assertion_quality(assertion, exp_val, exp_exc, "negative"),
                    "priority": "high",
                    "status": "approved" if outcome["resolved"] else "draft",
                    "covered_branches": [],
                    "rationale": f"Tests negative value handling on parameter '{pname}'.",
                }
            )

        # 2. Invalid input type probe (e.g., 'abc' for numeric parameter)
        invalid_probe = DEFAULT_INVALID_VALUES.get(ptype, None)
        if invalid_probe is not None or ptype in ("int", "float", "str", "list"):
            bad_args = list(base_args)
            bad_args[idx] = "abc" if ptype in ("int", "float") else invalid_probe
            outcome = evaluate_static_outcome(func_record, bad_args, {}, self_defaults=self_defaults)
            call_expr = _format_call(func_record, bad_args, {})
            detected_exc = outcome["exception"] if outcome["resolved"] and outcome["kind"] == "raise" else "TypeError"
            assertion = generate_assertion(call_expr, expected_exception=detected_exc)

            scenarios.append(
                {
                    "title": f"Invalid input type for '{pname}' ({repr(bad_args[idx])})",
                    "test_function_name": validate_identifier(f"test_{func_record['name']}_invalid_type_{pname}"),
                    "category": "negative",
                    "input_args": bad_args,
                    "input_kwargs": {},
                    "input_display": ", ".join(repr(a) for a in bad_args),
                    "expected_behavior": f"Expected: raise {detected_exc} for invalid {ptype} input (verify runtime behavior)",
                    "expected_value": "",
                    "expected_exception": detected_exc,
                    "actual_behavior_note": "Note: Python is dynamically typed — review whether the function checks type explicitly or raises TypeError during operations.",
                    "assertion_code": assertion,
                    "assertion_quality_score": score_assertion_quality(assertion, "", detected_exc, "negative"),
                    "priority": "medium",
                    "status": "draft",
                    "covered_branches": [],
                    "rationale": f"Probes type safety when passing {type(bad_args[idx]).__name__} to '{pname}' (expected {ptype}).",
                }
            )
        break  # Keep type probe focused on primary input to avoid noisy explosion

    return scenarios
