"""Execution branch path analyzer for if/elif/else, ternary, and try/except paths."""

from __future__ import annotations

import ast
from typing import Any

from analyzer.ast_analyzer import safe_unparse


def _summarize_outcome(stmts: list[ast.stmt]) -> dict[str, str]:
    """Identify the terminal return or raise outcome of a branch arm."""
    for stmt in stmts:
        if isinstance(stmt, ast.Return):
            return {
                "outcome_type": "return",
                "outcome_expr": safe_unparse(stmt.value) if stmt.value is not None else "None",
            }
        if isinstance(stmt, ast.Raise):
            exc_name = "Exception"
            if isinstance(stmt.exc, ast.Call) and isinstance(stmt.exc.func, ast.Name):
                exc_name = stmt.exc.func.id
            elif isinstance(stmt.exc, ast.Name):
                exc_name = stmt.exc.id
            return {"outcome_type": "raise", "outcome_expr": exc_name}
    return {"outcome_type": "fallthrough", "outcome_expr": ""}


def analyze_branches(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[dict[str, Any]]:
    """Build structured execution branches with predicates and outcomes."""
    branches: list[dict[str, Any]] = []
    counter = 1

    def _next_id() -> str:
        nonlocal counter
        bid = f"B{counter}"
        counter += 1
        return bid

    def _process_if(if_node: ast.If, negated_guards: list[str], is_elif: bool = False) -> None:
        cond_text = safe_unparse(if_node.test)
        outcome = _summarize_outcome(if_node.body)
        branches.append(
            {
                "branch_id": _next_id(),
                "kind": "elif" if is_elif else "if",
                "line": int(getattr(if_node, "lineno", 1)),
                "condition": cond_text,
                "active_guards": negated_guards + [cond_text],
                "label": f"{'elif' if is_elif else 'if'} {cond_text}",
                **outcome,
            }
        )

        # Recurse into nested ifs inside body
        for inner in if_node.body:
            if isinstance(inner, ast.If):
                _process_if(inner, negated_guards + [cond_text], is_elif=False)

        next_negated = negated_guards + [f"not ({cond_text})"]
        if if_node.orelse:
            if len(if_node.orelse) == 1 and isinstance(if_node.orelse[0], ast.If):
                _process_if(if_node.orelse[0], next_negated, is_elif=True)
            else:
                else_outcome = _summarize_outcome(if_node.orelse)
                branches.append(
                    {
                        "branch_id": _next_id(),
                        "kind": "else",
                        "line": int(getattr(if_node.orelse[0], "lineno", getattr(if_node, "lineno", 1))),
                        "condition": f"not ({cond_text})",
                        "active_guards": next_negated,
                        "label": f"else (when not {cond_text})",
                        **else_outcome,
                    }
                )
                for inner in if_node.orelse:
                    if isinstance(inner, ast.If):
                        _process_if(inner, next_negated, is_elif=False)

    for stmt in func_node.body:
        if isinstance(stmt, ast.If):
            _process_if(stmt, [], is_elif=False)
        elif isinstance(stmt, ast.Try):
            branches.append(
                {
                    "branch_id": _next_id(),
                    "kind": "try",
                    "line": int(getattr(stmt, "lineno", 1)),
                    "condition": "normal execution path",
                    "active_guards": [],
                    "label": "try block (no exception)",
                    **_summarize_outcome(stmt.body),
                }
            )
            for handler in stmt.handlers:
                exc_type = safe_unparse(handler.type) or "Exception"
                branches.append(
                    {
                        "branch_id": _next_id(),
                        "kind": "except",
                        "line": int(getattr(handler, "lineno", 1)),
                        "condition": f"raises {exc_type}",
                        "active_guards": [f"except {exc_type}"],
                        "label": f"except {exc_type}",
                        **_summarize_outcome(handler.body),
                    }
                )

    # Check if there is a trailing main/fallthrough return outside conditionals
    if not branches:
        branches.append(
            {
                "branch_id": _next_id(),
                "kind": "main",
                "line": int(getattr(func_node, "lineno", 1)),
                "condition": "unconditional path",
                "active_guards": [],
                "label": "default execution path",
                **_summarize_outcome(func_node.body),
            }
        )
    elif func_node.body and isinstance(func_node.body[-1], (ast.Return, ast.Raise)):
        last_stmt = func_node.body[-1]
        branches.append(
            {
                "branch_id": _next_id(),
                "kind": "fallthrough",
                "line": int(getattr(last_stmt, "lineno", 1)),
                "condition": "remaining paths fall through",
                "active_guards": [],
                "label": f"default tail -> {safe_unparse(last_stmt)}",
                **_summarize_outcome([last_stmt]),
            }
        )

    return branches
