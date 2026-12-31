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

    test_fns = [
        n for n in ast.walk(tree)
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_")
    ]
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


def verify_suite_file(file_path: str | Path) -> dict[str, Any]:
    """Verify a generated Pytest file exists on disk and passes AST verification."""
    path = Path(file_path)
    if not path.is_file():
        return {"exists": False, "syntax_valid": False, "test_function_count": 0, "assert_count": 0, "path": str(path)}
    stats = verify_pytest_script_source(path.read_text(encoding="utf-8", errors="ignore"))
    return {"exists": True, "size_bytes": path.stat().st_size, "path": str(path), **stats}


def verify_report_file(file_path: str | Path) -> dict[str, Any]:
    """Check exported report file presence and non-empty PDF/CSV magic signatures."""
    path = Path(file_path)
    if not path.is_file():
        return {"exists": False, "valid_signature": False, "size_bytes": 0}
    data = path.read_bytes()
    valid = data.startswith(b"%PDF-") if path.suffix.lower() == ".pdf" else len(data.strip()) > 0
    return {"exists": True, "valid_signature": valid, "size_bytes": len(data)}
