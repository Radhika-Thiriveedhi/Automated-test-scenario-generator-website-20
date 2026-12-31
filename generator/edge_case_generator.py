"""Edge-case scenario generator for loops, boolean toggles, whitespace, and extremes."""

from __future__ import annotations

from typing import Any

from generator._scenario_utils import build_evaluated_assertion, extract_generator_params, make_scenario_dict
from utils.constants import DEFAULT_VALID_VALUES
from utils.validators import validate_identifier


def generate_edge_cases(
    func_record: dict[str, Any],
    self_defaults: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Generate edge cases for collections, boolean flags, whitespace strings, and zero."""
    if func_record["name"] == "__init__":
        return []

    params = extract_generator_params(func_record, include_keyword_only=True)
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
            eval_info = build_evaluated_assertion(
                func_record,
                args,
                {},
                self_defaults,
                lambda exc: f"Raises {exc} on edge case ({label})",
                lambda val: f"Returns {repr(val)} on edge case ({label})",
                f"Edge case '{label}' for {p['name']} (review expected result)",
                "edge",
            )

            scenarios.append(
                make_scenario_dict(
                    f"Edge case ({label}): {p['name']} = {repr(edge_val)}",
                    validate_identifier(f"test_{func_record['name']}_edge_{label}_{p['name']}"),
                    "edge",
                    args,
                    {},
                    eval_info,
                    "Edge-case probe for cardinality, whitespace, or flag flip.",
                    "low",
                    f"Probes edge behavior ({label}) on parameter '{p['name']}'.",
                )
            )
        if scenarios:
            break

    return scenarios
