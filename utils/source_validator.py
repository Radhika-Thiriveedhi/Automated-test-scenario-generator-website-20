"""Static Python source syntax validation without execution."""

from __future__ import annotations

import ast
from dataclasses import dataclass


@dataclass
class SourceValidationResult:
    """Outcome of static syntax validation for a Python file."""

    valid: bool
    error_message: str = ""
    line_number: int | None = None
    line_count: int = 0


def validate_python_source(source_code: str, filename: str = "<source>") -> SourceValidationResult:
    """Validate Python source code using ast.parse without executing any code."""
    lines = source_code.splitlines()
    if not source_code.strip():
        return SourceValidationResult(valid=True, error_message="", line_count=len(lines))
    try:
        ast.parse(source_code, filename=filename)
        return SourceValidationResult(valid=True, error_message="", line_count=len(lines))
    except SyntaxError as exc:
        msg = f"SyntaxError at line {exc.lineno}: {exc.msg}"
        return SourceValidationResult(
            valid=False,
            error_message=msg,
            line_number=exc.lineno,
            line_count=len(lines),
        )
