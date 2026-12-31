"""Core Python AST parsing and expression formatting helpers."""

from __future__ import annotations

import ast
from typing import Any


def parse_source(source_code: str, filename: str = "<memory>") -> ast.Module | None:
    """Safely parse Python source text into an AST Module without executing it."""
    try:
        return ast.parse(source_code, filename=filename)
    except SyntaxError:
        return None


def safe_unparse(node: ast.AST | None) -> str:
    """Convert an AST node into readable Python syntax safely."""
    if node is None:
        return ""
    try:
        return ast.unparse(node)
    except Exception:
        return ""


def extract_referenced_names(node: ast.AST) -> set[str]:
    """Collect all variable identifier names referenced within an AST subtree."""
    return {child.id for child in ast.walk(node) if isinstance(child, ast.Name)}


def extract_numeric_literal(node: ast.AST) -> int | float | None:
    """Return numeric value if AST node represents an int/float literal or unary minus literal."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(
        node.value, bool
    ):
        return node.value
    if (
        isinstance(node, ast.UnaryOp)
        and isinstance(node.op, ast.USub)
        and isinstance(node.operand, ast.Constant)
        and isinstance(node.operand.value, (int, float))
        and not isinstance(node.operand.value, bool)
    ):
        return -node.operand.value
    return None


def summarize_ast_structure(func_node: ast.AST) -> dict[str, Any]:
    """Count high-level AST node categories inside a function body."""
    counts = {"if_nodes": 0, "loop_nodes": 0, "try_nodes": 0, "return_nodes": 0, "raise_nodes": 0}
    for child in ast.walk(func_node):
        if isinstance(child, ast.If):
            counts["if_nodes"] += 1
        elif isinstance(child, (ast.For, ast.AsyncFor, ast.While)):
            counts["loop_nodes"] += 1
        elif isinstance(child, ast.Try):
            counts["try_nodes"] += 1
        elif isinstance(child, ast.Return):
            counts["return_nodes"] += 1
        elif isinstance(child, ast.Raise):
            counts["raise_nodes"] += 1
    return counts
