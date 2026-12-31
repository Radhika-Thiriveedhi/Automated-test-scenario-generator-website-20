"""Boundary value and threshold detector for numeric and sized constraints."""

from __future__ import annotations

import ast
from typing import Any

from analyzer.ast_analyzer import extract_numeric_literal, safe_unparse


def _adjacent_values(threshold: int | float, op: ast.cmpop) -> list[int | float]:
    """Compute exact boundary values (below, on, above threshold) for a comparison operator."""
    step = 1 if isinstance(threshold, int) else 0.5
    candidates: list[int | float] = []
    if isinstance(threshold, int):
        candidates = [threshold - 1, threshold, threshold + 1]
    else:
        candidates = [round(threshold - step, 2), round(threshold, 2), round(threshold + step, 2)]

    # Always include zero when threshold is near zero or positive
    if threshold > 0 and 0 not in candidates:
        candidates.append(0)
    return list(dict.fromkeys(candidates))


def analyze_boundaries(
    func_node: ast.FunctionDef | ast.AsyncFunctionDef,
    parameters: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Extract threshold boundaries from AST comparisons, range() calls, and divisors."""
    param_names = {p["name"].lstrip("*") for p in parameters if p.get("kind") not in ("self", "cls")}
    boundaries: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    def _record(target: str, btype: str, values: list[Any], source_expr: str, line: int) -> None:
        key = (target, f"{btype}:{source_expr}")
        if key in seen:
            return
        seen.add(key)
        boundaries.append(
            {
                "parameter": target,
                "boundary_type": btype,
                "test_values": values,
                "source_expression": source_expr,
                "line": line,
            }
        )

    for node in ast.walk(func_node):
        if isinstance(node, ast.Compare):
            expr_str = safe_unparse(node)
            line = int(getattr(node, "lineno", 1))
            # Check param OP numeric_threshold
            if isinstance(node.left, ast.Name) and node.left.id in param_names:
                for op, comp in zip(node.ops, node.comparators):
                    num = extract_numeric_literal(comp)
                    if num is not None:
                        _record(
                            node.left.id,
                            "numeric_threshold",
                            _adjacent_values(num, op),
                            expr_str,
                            line,
                        )
            # Check len(param) OP numeric_threshold
            elif (
                isinstance(node.left, ast.Call)
                and isinstance(node.left.func, ast.Name)
                and node.left.func.id == "len"
                and node.left.args
                and isinstance(node.left.args[0], ast.Name)
                and node.left.args[0].id in param_names
            ):
                pname = node.left.args[0].id
                for op, comp in zip(node.ops, node.comparators):
                    num = extract_numeric_literal(comp)
                    if num is not None:
                        lengths = [max(0, int(num) - 1), max(0, int(num)), max(0, int(num) + 1)]
                        _record(pname, "length_threshold", list(dict.fromkeys(lengths)), expr_str, line)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):
            if isinstance(node.right, ast.Name) and node.right.id in param_names:
                _record(
                    node.right.id,
                    "zero_divisor",
                    [0, 1, -1],
                    safe_unparse(node),
                    int(getattr(node, "lineno", 1)),
                )

    return boundaries
