"""AST and integrity verifier for generated Pytest suites and exported reports."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any


def verify_pytest_script_source(source: str) -> dict[str, Any]:
    """Validate generated pytest code parses cleanly and contains real test assertions."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return {"syntax_valid": False, "test_function_count": 0, "assert_count": 0, "error": str(exc)}

    test_fns = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
    asserts = sum(1 for n in ast.walk(tree) if isinstance(n, ast.Assert))
    raises_calls = sum(
        1 for n in ast.walk(tree)
        if isinstance(n, ast.Attribute) and n.attr == "raises"
    )
    return {
        "syntax_valid": True,
        "test_function_count": len(test_fns),
        "assert_count": asserts + raises_calls,
        "error": "",
    }
