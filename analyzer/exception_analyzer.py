"""Exception and runtime hazard analyzer for Python AST functions."""

from __future__ import annotations

import ast
from typing import Any

from analyzer.ast_analyzer import safe_unparse


def analyze_exceptions(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[dict[str, Any]]:
    """Detect explicit raise sites, try/except handlers, and potential runtime hazards."""
    findings: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, int]] = set()

    def _add(kind: str, exc_type: str, line: int, detail: str, trigger_hint: str = "") -> None:
        key = (f"{kind}:{exc_type}", line)
        if key in seen_keys:
            return
        seen_keys.add(key)
        findings.append(
            {
                "kind": kind,
                "exception_type": exc_type,
                "line": line,
                "detail": detail,
                "trigger_hint": trigger_hint,
            }
        )

    # Walk parent-child pairs to detect raises guarded by If conditions
    def _walk_with_guard(stmts: list[ast.stmt], guard: str = "") -> None:
        for stmt in stmts:
            if isinstance(stmt, ast.If):
                cond = safe_unparse(stmt.test)
                _walk_with_guard(stmt.body, cond)
                _walk_with_guard(stmt.orelse, f"not ({cond})" if cond else guard)
            elif isinstance(stmt, ast.Raise):
                exc_name = "Exception"
                msg = ""
                if isinstance(stmt.exc, ast.Call):
                    exc_name = safe_unparse(stmt.exc.func) or "Exception"
                    if stmt.exc.args:
                        msg = safe_unparse(stmt.exc.args[0])
                elif stmt.exc is not None:
                    exc_name = safe_unparse(stmt.exc) or "Exception"
                _add(
                    "explicit_raise",
                    exc_name,
                    int(getattr(stmt, "lineno", 1)),
                    f"Raises {exc_name}({msg})" if msg else f"Raises {exc_name}",
                    guard or "explicit raise statement",
                )
            elif isinstance(stmt, ast.Try):
                _walk_with_guard(stmt.body, guard)
                for handler in stmt.handlers:
                    exc_name = safe_unparse(handler.type) or "Exception"
                    _add(
                        "except_handler",
                        exc_name,
                        int(getattr(handler, "lineno", 1)),
                        f"Handles {exc_name}",
                        f"trigger {exc_name} inside try block",
                    )
                    _walk_with_guard(handler.body, guard)

    _walk_with_guard(func_node.body)

    # Detect unguarded division/modulo or indexing hazards
    for node in ast.walk(func_node):
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):
            divisor_expr = safe_unparse(node.right)
            if isinstance(node.right, ast.Name):
                _add(
                    "potential_hazard",
                    "ZeroDivisionError",
                    int(getattr(node, "lineno", 1)),
                    f"Division by '{divisor_expr}' may fail when {divisor_expr} == 0",
                    f"{divisor_expr} == 0",
                )
        elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
            _add(
                "potential_hazard",
                "IndexError",
                int(getattr(node, "lineno", 1)),
                f"Subscript access on '{node.value.id}' may fail if empty or out of bounds",
                f"{node.value.id} == []",
            )

    return findings
