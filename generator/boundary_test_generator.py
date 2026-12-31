"""Boundary value test scenario generator (K-1, K, K+1, zero, empty)."""

from __future__ import annotations

from typing import Any

from generator._scenario_utils import build_evaluated_assertion, extract_generator_params, make_scenario_dict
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

    params = extract_generator_params(func_record, include_keyword_only=False)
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
            eval_info = build_evaluated_assertion(
                func_record,
                args,
                {},
                self_defaults,
                lambda exc: f"Raises {exc} at boundary {pname}={repr(candidate_val)}",
                lambda val: f"Returns {repr(val)} at boundary {pname}={repr(candidate_val)}",
                f"Boundary check at {pname}={repr(candidate_val)} (review expected result)",
                "boundary",
            )

            slug = validate_identifier(
                f"test_{func_record['name']}_boundary_{pname}_{str(candidate_val).replace('-', 'neg_')}"
            )
            scenarios.append(
                make_scenario_dict(
                    f"Boundary threshold: {pname} = {repr(candidate_val)}",
                    slug,
                    "boundary",
                    args,
                    {},
                    eval_info,
                    f"Derived from AST threshold '{binfo.get('source_expression', '')}' at line {binfo.get('line', 1)}.",
                    "high",
                    f"Smart boundary test for condition '{binfo.get('source_expression', '')}'.",
                )
            )

    return scenarios
