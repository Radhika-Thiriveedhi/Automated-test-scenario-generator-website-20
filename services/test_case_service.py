"""Test scenario review, editing, deduplication, and approval workflow service."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from generator.assertion_generator import generate_assertion, score_assertion_quality
from models.function_model import FunctionModel
from models.test_case_model import TestCaseModel
from utils.validators import parse_safe_python_literal, validate_identifier


def update_test_case_scenario(
    conn: sqlite3.Connection,
    test_case_id: int,
    title: str,
    category: str,
    raw_args: str,
    raw_kwargs: str,
    expected_value_raw: str,
    expected_exception: str,
    actual_behavior_note: str,
    priority: str,
    status: str,
    rationale: str,
) -> None:
    """Update a scenario's inputs, expected output, assertion, and review status."""
    tc = TestCaseModel.get_by_id(conn, test_case_id)
    if not tc:
        raise ValueError(f"Test case {test_case_id} not found.")
    fn = FunctionModel.get_by_id(conn, int(tc["function_id"]))

    _, args_val, _ = parse_safe_python_literal(raw_args or "[]")
    if not isinstance(args_val, list):
        args_val = [args_val] if raw_args.strip() else []

    _, kwargs_val, _ = parse_safe_python_literal(raw_kwargs or "{}")
    if not isinstance(kwargs_val, dict):
        kwargs_val = {}

    call_parts = [repr(a) for a in args_val] + [f"{k}={repr(v)}" for k, v in kwargs_val.items()]
    arg_str = ", ".join(call_parts)
    if fn and fn.get("is_method") and fn.get("class_name"):
        call_expr = f"target_instance.{fn['name']}({arg_str})"
    else:
        call_expr = f"{tc['function_name']}({arg_str})"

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
        exp_behavior = tc.get("expected_behavior", "Verify behavior")
        exp_val_str = ""

    quality = score_assertion_quality(assertion, exp_val_str, exc_clean, category)

    TestCaseModel.update(
        conn,
        test_case_id,
        {
            "title": title.strip() or tc["title"],
            "test_function_name": validate_identifier(tc["test_function_name"]),
            "category": category,
            "input_args": args_val,
            "input_kwargs": kwargs_val,
            "input_display": arg_str or "()",
            "expected_behavior": exp_behavior,
            "expected_value": exp_val_str,
            "expected_exception": exc_clean,
            "actual_behavior_note": actual_behavior_note.strip(),
            "assertion_code": assertion,
            "assertion_quality_score": quality,
            "priority": priority,
            "status": status,
            "rationale": rationale.strip(),
        },
    )


def get_test_quality_metrics(test_cases: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute summary metrics for the Test Quality Analyzer widget."""
    if not test_cases:
        return {"avg_quality": 0, "weak_count": 0, "duplicate_count": 0, "approved_count": 0}
    non_dup = [t for t in test_cases if not t.get("is_duplicate")]
    avg_q = round(sum(int(t.get("assertion_quality_score", 80)) for t in non_dup) / len(non_dup), 1) if non_dup else 0
    return {
        "avg_quality": avg_q,
        "weak_count": sum(1 for t in non_dup if int(t.get("assertion_quality_score", 80)) < 60),
        "duplicate_count": sum(1 for t in test_cases if t.get("is_duplicate")),
        "approved_count": sum(1 for t in non_dup if t.get("status") in ("approved", "edited")),
    }
