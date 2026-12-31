"""Shared AST conversion helpers for scanner modules."""

from __future__ import annotations

import ast


def safe_unparse(node: ast.AST | None) -> str:
    """Safely unparse an AST node to source text, returning empty string on failure."""
    if node is None:
        return ""
    try:
        return ast.unparse(node)
    except Exception:
        return ""
