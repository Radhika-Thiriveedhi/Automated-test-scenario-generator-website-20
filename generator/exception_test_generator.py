"""Exception-triggering test scenario generator."""

from __future__ import annotations

import re
from typing import Any

from generator.assertion_generator import evaluate_static_outcome, generate_assertion, score_assertion_quality
from generator.positive_test_generator import _format_call
from utils.constants import DEFAULT_VALID_VALUES
from utils.validators import validate_identifier


def _build_trigger_args(params: list[dict[str, Any]], exc_info: dict[str, Any]) -> list[Any]:
    hint = exc_info.get("trigger_hint", "")
    exc_type = exc_info.get("exception_type", "ValueError")
    args = [DEFAULT_VALID_VALUES.get(p.get("inferred_type", "any"), 10) for p in params]

    for idx, p in enumerate(params):
        pname = p["name"]
        if f"{pname} == 0" in hint or (exc_type == "ZeroDivisionError" and "divisor" in pname.lower()):
            args[idx] = 0
            return args
        m_lt = re.search(rf"\b{re.escape(pname)}\s*<\s*(-?\d+(?:\.\d+)?)", hint)
        if m_lt:
            bound = float(m_lt.group(1))
            args[idx] = int(bound) - 1 if bound == int(bound) else bound - 1.0
            return args
        m_le = re.search(rf"\b{re.escape(pname)}\s*<=\s*(-?\d+(?:\.\d+)?)", hint)
        if m_le:
            bound = float(m_le.group(1))
            args[idx] = int(bound) if bound == int(bound) else bound
            return args
        m_gt = re.search(rf"\b{re.escape(pname)}\s*>\s*(-?\d+(?:\.\d+)?)", hint)
        if m_gt:
            bound = float(m_gt.group(1))
            args[idx] = int(bound) + 5 if bound == int(bound) else bound + 5.0
            return args
        if f"not {pname}" in hint or f"{pname} == []" in hint:
            args[idx] = [] if p.get("inferred_type") == "list" else ""
            return args

    # Fallback: force invalid value on first parameter
    if args:
        first_type = params[0].get("inferred_type", "any")
        args[0] = [] if first_type == "list" else (-1 if first_type in ("int", "float") else "")
    return args


def generate_exception_tests(
    func_record: dict[str, Any],
    self_defaults: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Generate pytest.raises scenarios for explicit raises and runtime hazards."""
    if func_record["name"] == "__init__":
        return []

    exceptions = func_record.get("exceptions", [])
    if not exceptions:
        return []

    params = [
        p for p in func_record.get("parameters", [])
        if p.get("kind") not in ("self", "cls", "var_positional", "var_keyword", "keyword_only")
    ]
    if not params:
        return []

    scenarios: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    for idx, exc_info in enumerate(exceptions):
        exc_type = exc_info.get("exception_type", "ValueError")
        args = _build_trigger_args(params, exc_info)
        outcome = evaluate_static_outcome(func_record, args, {}, self_defaults=self_defaults)

        final_exc = outcome["exception"] if (outcome["resolved"] and outcome["kind"] == "raise") else exc_type
        key = (final_exc, repr(args))
        if key in seen:
            continue
        seen.add(key)

        call_expr = _format_call(func_record, args, {})
        assertion = generate_assertion(call_expr, expected_exception=final_exc)
        slug = validate_identifier(f"test_{func_record['name']}_raises_{final_exc}_{idx + 1}")

        scenarios.append(
            {
                "title": f"Exception path: raises {final_exc}",
                "test_function_name": slug,
                "category": "exception",
                "input_args": args,
                "input_kwargs": {},
                "input_display": ", ".join(repr(a) for a in args),
                "expected_behavior": f"Raises {final_exc} ({exc_info.get('detail', '')})",
                "expected_value": "",
                "expected_exception": final_exc,
                "actual_behavior_note": f"Guard hint: {exc_info.get('trigger_hint', 'n/a')} (line {exc_info.get('line', 1)}).",
                "assertion_code": assertion,
                "assertion_quality_score": score_assertion_quality(assertion, "", final_exc, "exception"),
                "priority": "high",
                "status": "approved" if outcome["resolved"] and outcome["kind"] == "raise" else "draft",
                "covered_branches": [],
                "rationale": f"Verifies {final_exc} protection from AST line {exc_info.get('line', 1)}.",
            }
        )

    return scenarios
