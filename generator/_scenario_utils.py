"""Shared helpers for scenario generators to evaluate outcomes and filter parameters."""

from __future__ import annotations

from typing import Any

from generator.assertion_generator import evaluate_static_outcome, generate_assertion, score_assertion_quality
from generator.positive_test_generator import _format_call


def extract_generator_params(
    func_record: dict[str, Any],
    include_keyword_only: bool = False,
) -> list[dict[str, Any]]:
    """Return non-implicit parameters for scenario generation."""
    excluded = {"self", "cls", "var_positional", "var_keyword"}
    if not include_keyword_only:
        excluded.add("keyword_only")
    return [p for p in func_record.get("parameters", []) if p.get("kind") not in excluded]


def build_evaluated_assertion(
    func_record: dict[str, Any],
    args: list[Any],
    kwargs: dict[str, Any],
    self_defaults: dict[str, Any] | None,
    raise_behavior_fn,
    return_behavior_fn,
    fallback_behavior: str,
    category: str,
) -> dict[str, Any]:
    """Evaluate a candidate call statically and construct consistent assertion metadata."""
    outcome = evaluate_static_outcome(func_record, args, kwargs, self_defaults=self_defaults)
    call_expr = _format_call(func_record, args, kwargs)

    if outcome["resolved"] and outcome["kind"] == "raise":
        exp_exc = outcome["exception"]
        assertion = generate_assertion(call_expr, expected_exception=exp_exc)
        exp_behavior = raise_behavior_fn(exp_exc)
        exp_val = ""
    elif outcome["resolved"] and outcome["kind"] == "return":
        assertion = generate_assertion(call_expr, expected_value=outcome["value"], has_exact_value=True)
        exp_behavior = return_behavior_fn(outcome["value"])
        exp_val = repr(outcome["value"])
        exp_exc = ""
    else:
        assertion = generate_assertion(
            call_expr,
            has_exact_value=False,
            inferred_return_type=func_record.get("inferred_return_type", "Any"),
        )
        exp_behavior = fallback_behavior
        exp_val = ""
        exp_exc = ""

    return {
        "assertion_code": assertion,
        "assertion_quality_score": score_assertion_quality(assertion, exp_val, exp_exc, category),
        "expected_behavior": exp_behavior,
        "expected_value": exp_val,
        "expected_exception": exp_exc,
        "resolved": bool(outcome["resolved"]),
    }
