"""Shared builder for manually edited or custom test scenarios."""

from __future__ import annotations

from typing import Any

from generator.assertion_generator import generate_assertion, score_assertion_quality
from utils.validators import parse_safe_python_literal


def build_manual_scenario_spec(
    func_record: dict[str, Any] | None,
    fallback_fn_name: str,
    raw_args: str,
    raw_kwargs: str,
    expected_value_raw: str,
    expected_exception: str,
    category: str,
    default_behavior: str = "Verify behavior",
) -> dict[str, Any]:
    """Parse args/kwargs and compute assertion code + quality score consistently."""
    ok_a, args_val, _ = parse_safe_python_literal(raw_args or "[]")
    if not ok_a or not isinstance(args_val, list):
        args_val = [args_val] if raw_args.strip() else []

    ok_k, kwargs_val, _ = parse_safe_python_literal(raw_kwargs or "{}")
    if not ok_k or not isinstance(kwargs_val, dict):
        kwargs_val = {}

    call_parts = [repr(a) for a in args_val] + [f"{k}={repr(v)}" for k, v in kwargs_val.items()]
    arg_str = ", ".join(call_parts)
    fn_name = func_record["name"] if func_record else fallback_fn_name
    if func_record and func_record.get("is_method") and func_record.get("class_name"):
        call_expr = f"target_instance.{fn_name}({arg_str})"
    else:
        call_expr = f"{fn_name}({arg_str})"

    exc_clean = (expected_exception or "").strip()
    if exc_clean:
        assertion = generate_assertion(call_expr, expected_exception=exc_clean)
        exp_behavior = f"Raises {exc_clean}"
        exp_val_str = ""
    elif expected_value_raw.strip():
        _, parsed_exp, _ = parse_safe_python_literal(expected_value_raw)
        assertion = generate_assertion(call_expr, expected_value=parsed_exp, has_exact_value=True)
        exp_behavior = f"Returns {repr(parsed_exp)}"
        exp_val_str = repr(parsed_exp)
    else:
        assertion = generate_assertion(call_expr, has_exact_value=False)
        exp_behavior = default_behavior
        exp_val_str = ""

    quality = score_assertion_quality(assertion, exp_val_str, exc_clean, category)
    return {
        "input_args": args_val,
        "input_kwargs": kwargs_val,
        "input_display": arg_str or "()",
        "expected_behavior": exp_behavior,
        "expected_value": exp_val_str,
        "expected_exception": exc_clean,
        "assertion_code": assertion,
        "assertion_quality_score": quality,
    }
