"""AST-based Python function and class method extractor."""

from __future__ import annotations

import ast
from typing import Any

from scanner.parameter_extractor import extract_parameters
from scanner.source_reader import slice_source_lines


def _safe_unparse(node: ast.AST | None) -> str:
    if node is None:
        return ""
    try:
        return ast.unparse(node)
    except Exception:
        return ""


def _build_function_record(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    source_code: str,
    class_name: str | None = None,
) -> dict[str, Any]:
    is_method = class_name is not None
    decorators = [_safe_unparse(dec) for dec in node.decorator_list if _safe_unparse(dec)]
    line_start = int(getattr(node, "lineno", 1))
    line_end = int(getattr(node, "end_lineno", line_start))
    qualified_name = f"{class_name}.{node.name}" if class_name else node.name

    return {
        "name": node.name,
        "qualified_name": qualified_name,
        "class_name": class_name,
        "is_method": is_method,
        "is_async": isinstance(node, ast.AsyncFunctionDef),
        "decorators": decorators,
        "return_annotation": _safe_unparse(node.returns),
        "docstring": ast.get_docstring(node) or "",
        "line_start": line_start,
        "line_end": line_end,
        "loc": max(1, line_end - line_start + 1),
        "source_snippet": slice_source_lines(source_code, line_start, line_end),
        "parameters": extract_parameters(node, is_method=is_method),
        "ast_node": node,
    }


def extract_functions(tree: ast.AST, source_code: str = "") -> list[dict[str, Any]]:
    """Extract module-level functions and class methods from an AST module."""
    extracted: list[dict[str, Any]] = []

    for node in getattr(tree, "body", []):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            extracted.append(_build_function_record(node, source_code, class_name=None))
        elif isinstance(node, ast.ClassDef):
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    extracted.append(_build_function_record(child, source_code, class_name=node.name))

    return extracted
