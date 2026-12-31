"""Input type expectation and negative-type-probe analyzer."""

from __future__ import annotations

from typing import Any

from utils.constants import DEFAULT_INVALID_VALUES, DEFAULT_VALID_VALUES


def analyze_input_types(parameters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Map each callable parameter to valid sample types and invalid type probes."""
    specs: list[dict[str, Any]] = []
    for param in parameters:
        if param.get("kind") in ("self", "cls"):
            continue
        inferred = param.get("inferred_type", "any")
        specs.append(
            {
                "name": param["name"].lstrip("*"),
                "expected_type": inferred,
                "default_valid": DEFAULT_VALID_VALUES.get(inferred, "sample"),
                "invalid_probe": DEFAULT_INVALID_VALUES.get(inferred, None),
                "has_default": bool(param.get("has_default")),
                "default_value": param.get("default_value", ""),
            }
        )
    return specs
