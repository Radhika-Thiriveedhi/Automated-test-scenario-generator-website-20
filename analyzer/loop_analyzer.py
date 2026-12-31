"""Loop structure and iteration-cardinality analyzer."""

from __future__ import annotations

import ast
from typing import Any

from analyzer.ast_analyzer import safe_unparse


def analyze_loops(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[dict[str, Any]]:
    """Detect for/while loops and comprehensions along with iteration hints."""
    loops: list[dict[str, Any]] = []
    for node in ast.walk(func_node):
        if isinstance(node, (ast.For, ast.AsyncFor)):
            iter_expr = safe_unparse(node.iter)
            has_break = any(isinstance(c, ast.Break) for c in ast.walk(node))
            loops.append(
                {
                    "kind": "for",
                    "line": int(getattr(node, "lineno", 1)),
                    "target": safe_unparse(node.target),
                    "iterable": iter_expr,
                    "has_break": has_break,
                    "suggested_cases": ["0 iterations (empty)", "1 iteration", "multiple iterations"],
                }
            )
        elif isinstance(node, ast.While):
            loops.append(
                {
                    "kind": "while",
                    "line": int(getattr(node, "lineno", 1)),
                    "target": "",
                    "iterable": safe_unparse(node.test),
                    "has_break": any(isinstance(c, ast.Break) for c in ast.walk(node)),
                    "suggested_cases": ["condition false initially", "loop runs once", "exit boundary"],
                }
            )
        elif isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp)):
            loops.append(
                {
                    "kind": "comprehension",
                    "line": int(getattr(node, "lineno", 1)),
                    "target": "",
                    "iterable": safe_unparse(node),
                    "has_break": False,
                    "suggested_cases": ["empty sequence", "single element", "mixed elements"],
                }
            )
    return loops
