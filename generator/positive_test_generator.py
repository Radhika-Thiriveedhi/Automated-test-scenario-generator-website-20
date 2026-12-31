"""Positive (valid input) test scenario generator."""

from __future__ import annotations

import ast
import re
from typing import Any

from analyzer.ast_analyzer import extract_numeric_literal
from generator.assertion_generator import evaluate_static_outcome, generate_assertion, score_assertion_quality
from utils.constants import DEFAULT_VALID_VALUES
from utils.validators import validate_identifier


def _pick_branch_value(param_name: str, inferred_type: str, branch_condition: str) -> Any:
    """Choose a realistic input value satisfying combined positive and negated branch guards."""
    cond = (branch_condition or "").strip()

    # Check string literal equality (not negated)
    cleaned_non_neg = re.sub(r"not\s*\([^)]+\)", "", cond)
    str_match = re.search(rf"""{re.escape(param_name)}[^=]*==\s*['"]([^'"]+)['"]""", cleaned_non_neg)
    if str_match:
        return str_match.group(1)

    # Solve numeric lower/upper intervals across positive and negated guards
    lower: float | None = None
    upper: float | None = None
    exact: int | float | None = None

    # First parse positive clauses (outside not(...))
    for op, raw_num in re.findall(rf"\b{re.escape(param_name)}\s*(>=|<=|>|<|==)\s*(-?\d+(?:\.\d+)?)", cleaned_non_neg):
        num = float(raw_num) if "." in raw_num else int(raw_num)
        if op == "==":
            exact = num
        elif op == ">=":
            lower = num if lower is None else max(lower, num)
        elif op == ">":
            step = 1 if isinstance(num, int) else 0.5
            lower = num + step if lower is None else max(lower, num + step)
        elif op == "<=":
            upper = num if upper is None else min(upper, num)
        elif op == "<":
            step = 1 if isinstance(num, int) else 0.5
            upper = num - step if upper is None else min(upper, num - step)

    # Also invert negated guards like "not (age < 0)" -> age >= 0, "not (age >= 18)" -> age <= 17
    for neg_body in re.findall(r"not\s*\(([^)]+)\)", cond):
        for op, raw_num in re.findall(rf"\b{re.escape(param_name)}\s*(>=|<=|>|<)\s*(-?\d+(?:\.\d+)?)", neg_body):
            num = float(raw_num) if "." in raw_num else int(raw_num)
            step = 1 if isinstance(num, int) else 0.5
            if op == "<":
                lower = num if lower is None else max(lower, num)
            elif op == "<=":
                lower = num + step if lower is None else max(lower, num + step)
            elif op == ">=":
                upper = num - step if upper is None else min(upper, num - step)
            elif op == ">":
                upper = num if upper is None else min(upper, num)

    if exact is not None:
        return exact
    if lower is not None and upper is not None and upper >= lower:
        mid = (lower + upper) / 2
        if inferred_type == "int" or (isinstance(lower, int) and isinstance(upper, int)):
            candidate = int(round(mid))
            return max(int(lower), min(int(upper), candidate))
        return round(mid, 2)
    if lower is not None:
        val = lower + (7 if lower >= 10 else 2)
        return int(val) if inferred_type == "int" and float(val).is_integer() else val
    if upper is not None:
        val = upper - 1 if upper <= 0 else max(0, upper - 2)
        return int(val) if inferred_type == "int" and float(val).is_integer() else val

    lname = param_name.lower()
    if "email" in lname:
        return "alex.taylor@company.org"
    if "code" in lname or "promo" in lname:
        return "SAVE10"
    if "method" in lname:
        return "card"
    if inferred_type == "int":
        return 10
    if inferred_type == "float":
        return 100.0
    if inferred_type == "bool":
        return True
    if inferred_type == "str":
        return "valid_sample"
    if inferred_type == "list":
        return [10, 20, 30]
    if inferred_type == "dict":
        return {"id": 1}
    return DEFAULT_VALID_VALUES.get(inferred_type, "valid_value")


def _format_call(func_record: dict[str, Any], args: list[Any], kwargs: dict[str, Any]) -> str:
    parts = [repr(a) for a in args] + [f"{k}={repr(v)}" for k, v in kwargs.items()]
    arg_str = ", ".join(parts)
    if func_record.get("is_method"):
        cls_name = func_record.get("class_name") or "TargetClass"
        if func_record["name"] == "__init__":
            return f"{cls_name}({arg_str})"
        if "staticmethod" in func_record.get("decorators", []) or "classmethod" in func_record.get("decorators", []):
            return f"{cls_name}.{func_record['name']}({arg_str})"
        return f"target_instance.{func_record['name']}({arg_str})"
    return f"{func_record['name']}({arg_str})"


def generate_positive_tests(
    func_record: dict[str, Any],
    self_defaults: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Generate positive (valid-input) test scenarios for each non-raising branch."""
    if func_record["name"] == "__init__":
        return []

    params = [p for p in func_record.get("parameters", []) if p.get("kind") not in ("self", "cls", "var_positional", "var_keyword")]
    branches = func_record.get("branches", []) or [{"branch_id": "B1", "condition": "default", "outcome_type": "return"}]

    scenarios: list[dict[str, Any]] = []
    seen_inputs: set[str] = set()

    for idx, branch in enumerate(branches):
        if branch.get("outcome_type") == "raise":
            continue

        guards_text = " and ".join(branch.get("active_guards") or [branch.get("condition", "")])
        args: list[Any] = []
        kwargs: dict[str, Any] = {}

        for p in params:
            pname = p["name"]
            ptype = p.get("inferred_type", "any")
            if p.get("kind") == "keyword_only":
                if p.get("has_default") and idx == 0:
                    try:
                        kwargs[pname] = ast.literal_eval(p["default_value"])
                    except Exception:
                        kwargs[pname] = _pick_branch_value(pname, ptype, guards_text)
                else:
                    kwargs[pname] = _pick_branch_value(pname, ptype, guards_text)
            else:
                val = _pick_branch_value(pname, ptype, guards_text)
                # Ensure divisor params are never zero in positive tests
                if "non-zero divisor" in " ".join(p.get("constraints", [])) and val == 0:
                    val = 2
                args.append(val)

        outcome = evaluate_static_outcome(func_record, args, kwargs, self_defaults=self_defaults)
        if outcome["resolved"] and outcome["kind"] == "raise":
            # Try tuning negative integers to safe positives for default valid case
            tuned_args = [abs(v) + 5 if isinstance(v, (int, float)) and v <= 0 else v for v in args]
            outcome2 = evaluate_static_outcome(func_record, tuned_args, kwargs, self_defaults=self_defaults)
            if outcome2["kind"] != "raise":
                args = tuned_args
                outcome = outcome2
            else:
                continue

        input_key = repr((args, kwargs))
        if input_key in seen_inputs:
            continue
        seen_inputs.add(input_key)

        call_expr = _format_call(func_record, args, kwargs)
        has_exact = outcome["resolved"] and outcome["kind"] == "return"
        exp_val = outcome["value"] if has_exact else ""
        assertion = generate_assertion(
            call_expr,
            expected_value=exp_val,
            has_exact_value=has_exact,
            inferred_return_type=func_record.get("inferred_return_type", "Any"),
        )
        display = ", ".join([repr(a) for a in args] + [f"{k}={repr(v)}" for k, v in kwargs.items()]) or "()"
        branch_id = branch.get("branch_id", f"B{idx + 1}")
        fn_slug = validate_identifier(f"test_{func_record['name']}_positive_{branch_id.lower()}")

        scenarios.append(
            {
                "title": f"Valid path ({branch.get('label', branch_id)})",
                "test_function_name": fn_slug,
                "category": "positive",
                "input_args": args,
                "input_kwargs": kwargs,
                "input_display": display,
                "expected_behavior": f"Returns {repr(exp_val)}" if has_exact else f"Returns valid {func_record.get('inferred_return_type', 'result')} (review expected value)",
                "expected_value": repr(exp_val) if has_exact else "",
                "expected_exception": "",
                "actual_behavior_note": "Verified statically via AST path simulation" if has_exact else "Static AST could not resolve dynamic expression; review expected value before running.",
                "assertion_code": assertion,
                "assertion_quality_score": score_assertion_quality(assertion, repr(exp_val) if has_exact else "", "", "positive"),
                "priority": "high" if idx == 0 else "medium",
                "status": "approved" if has_exact else "draft",
                "covered_branches": [branch_id],
                "rationale": f"Exercises valid execution branch {branch_id}: {branch.get('condition', 'default path')}",
            }
        )

    return scenarios
