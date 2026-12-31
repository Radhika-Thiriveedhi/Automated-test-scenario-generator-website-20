"""Return path and return type analyzer for Python functions."""

from __future__ import annotations

import ast
from typing import Any

from analyzer.ast_analyzer import safe_unparse


def _infer_return_expr_type(value_node: ast.AST | None) -> str:
    if value_node is None:
        return "None"
    if isinstance(value_node, ast.Constant):
        if value_node.value is None:
            return "None"
        return type(value_node.value).__name__
    if isinstance(value_node, ast.Compare):
        return "bool"
    if isinstance(value_node, ast.BinOp):
        if isinstance(value_node.op, ast.Div):
            return "float"
        return "number"
    if isinstance(value_node, ast.Call) and isinstance(node_fn := value_node.func, ast.Name):
        if node_fn.id == "round":
            return "float"
        if node_fn.id in ("int", "len"):
            return "int"
        if node_fn.id in ("str",):
            return "str"
        if node_fn.id in ("bool",):
            return "bool"
    if isinstance(value_node, ast.List):
        return "list"
    if isinstance(value_node, ast.Dict):
        return "dict"
    return "Any"


def analyze_returns(
    func_node: ast.FunctionDef | ast.AsyncFunctionDef,
    return_annotation: str = "",
) -> dict[str, Any]:
    """Collect explicit return statements and infer aggregate return type."""
    returns: list[dict[str, Any]] = []
    inferred_types: list[str] = []

    for node in ast.walk(func_node):
        if isinstance(node, ast.Return):
            expr = safe_unparse(node.value) if node.value is not None else "None"
            rtype = _infer_return_expr_type(node.value)
            inferred_types.append(rtype)
            returns.append(
                {
                    "line": int(getattr(node, "lineno", 1)),
                    "expression": expr,
                    "inferred_type": rtype,
                    "is_literal": isinstance(node.value, ast.Constant),
                }
            )

    if return_annotation:
        summary_type = return_annotation
    else:
        unique = [t for t in dict.fromkeys(inferred_types) if t != "Any"]
        summary_type = " | ".join(unique) if unique else ("None" if not returns else "Any")

    return {"inferred_return_type": summary_type, "returns": returns}
