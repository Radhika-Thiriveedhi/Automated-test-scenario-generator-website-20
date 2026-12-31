"""Conditional statement and predicate extractor for Python functions."""

from __future__ import annotations

import ast
from typing import Any

from analyzer.ast_analyzer import extract_numeric_literal, extract_referenced_names, safe_unparse


def _extract_comparisons(expr: ast.AST) -> list[dict[str, Any]]:
    comps: list[dict[str, Any]] = []
    for node in ast.walk(expr):
        if isinstance(node, ast.Compare):
            left_str = safe_unparse(node.left)
            for op, right in zip(node.ops, node.comparators):
                op_str = safe_unparse(op) if hasattr(op, "__class__") else ""
                op_map = {
                    ast.Lt: "<",
                    ast.LtE: "<=",
                    ast.Gt: ">",
                    ast.GtE: ">=",
                    ast.Eq: "==",
                    ast.NotEq: "!=",
                    ast.In: "in",
                    ast.NotIn: "not in",
                    ast.Is: "is",
                    ast.IsNot: "is not",
                }
                op_symbol = op_map.get(type(op), op_str or "cmp")
                comps.append(
                    {
                        "left": left_str,
                        "operator": op_symbol,
                        "right": safe_unparse(right),
                        "numeric_right": extract_numeric_literal(right),
                    }
                )
    return comps


def analyze_conditions(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[dict[str, Any]]:
    """Identify if/elif conditions, ternary expressions, and assert predicates."""
    conditions: list[dict[str, Any]] = []

    def _walk_if_chain(if_node: ast.If, depth: int = 0, is_elif: bool = False) -> None:
        cond_expr = safe_unparse(if_node.test)
        kind = "elif" if is_elif else "if"
        conditions.append(
            {
                "kind": kind,
                "line": int(getattr(if_node, "lineno", 1)),
                "depth": depth,
                "expression": cond_expr,
                "variables": sorted(extract_referenced_names(if_node.test)),
                "comparisons": _extract_comparisons(if_node.test),
                "has_else": bool(if_node.orelse),
            }
        )
        for stmt in if_node.body:
            if isinstance(stmt, ast.If):
                _walk_if_chain(stmt, depth=depth + 1, is_elif=False)
        if len(if_node.orelse) == 1 and isinstance(if_node.orelse[0], ast.If):
            _walk_if_chain(if_node.orelse[0], depth=depth, is_elif=True)
        else:
            for stmt in if_node.orelse:
                if isinstance(stmt, ast.If):
                    _walk_if_chain(stmt, depth=depth + 1, is_elif=False)

    for stmt in func_node.body:
        if isinstance(stmt, ast.If):
            _walk_if_chain(stmt, depth=0, is_elif=False)

    # Also capture inline ternary IfExp and Assert nodes
    for node in ast.walk(func_node):
        if isinstance(node, ast.IfExp):
            conditions.append(
                {
                    "kind": "ternary",
                    "line": int(getattr(node, "lineno", 1)),
                    "depth": 0,
                    "expression": safe_unparse(node.test),
                    "variables": sorted(extract_referenced_names(node.test)),
                    "comparisons": _extract_comparisons(node.test),
                    "has_else": True,
                }
            )
        elif isinstance(node, ast.Assert):
            conditions.append(
                {
                    "kind": "assert",
                    "line": int(getattr(node, "lineno", 1)),
                    "depth": 0,
                    "expression": safe_unparse(node.test),
                    "variables": sorted(extract_referenced_names(node.test)),
                    "comparisons": _extract_comparisons(node.test),
                    "has_else": False,
                }
            )

    return conditions
