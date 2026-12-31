"""AST-based Python class extractor."""

from __future__ import annotations

import ast
from typing import Any


def _safe_unparse(node: ast.AST) -> str:
    try:
        return ast.unparse(node)
    except Exception:
        return ""


def extract_classes(tree: ast.AST) -> list[dict[str, Any]]:
    """Extract top-level and nested class definitions with bases, decorators, and methods."""
    classes: list[dict[str, Any]] = []

    for node in getattr(tree, "body", []):
        if isinstance(node, ast.ClassDef):
            methods = [
                child.name
                for child in node.body
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            classes.append(
                {
                    "name": node.name,
                    "base_classes": [_safe_unparse(base) for base in node.bases if _safe_unparse(base)],
                    "decorators": [_safe_unparse(dec) for dec in node.decorator_list if _safe_unparse(dec)],
                    "docstring": ast.get_docstring(node) or "",
                    "line_start": int(getattr(node, "lineno", 1)),
                    "line_end": int(getattr(node, "end_lineno", getattr(node, "lineno", 1))),
                    "method_count": len(methods),
                    "methods": methods,
                    "ast_node": node,
                }
            )
    return classes
