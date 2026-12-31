"""Input and payload validators for TestForge."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path
from typing import Any

from utils.constants import SCENARIO_CATEGORIES, SCENARIO_STATUSES


PYTHON_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def validate_project_name(name: str) -> tuple[bool, str]:
    """Validate project name length and characters."""
    cleaned = (name or "").strip()
    if len(cleaned) < 2:
        return False, "Project name must be at least 2 characters long."
    if len(cleaned) > 80:
        return False, "Project name cannot exceed 80 characters."
    return True, cleaned


def validate_allowed_upload(filename: str, allowed_extensions: set[str]) -> tuple[bool, str]:
    """Check whether filename has an allowed extension."""
    if not filename or "." not in filename:
        return False, "Please select a valid .py or .zip file."
    ext = Path(filename).suffix.lower()
    if ext not in allowed_extensions:
        return False, f"Unsupported file type '{ext}'. Allowed types: {', '.join(sorted(allowed_extensions))}."
    return True, ext


def validate_identifier(name: str, fallback: str = "test_generated_case") -> str:
    """Ensure a valid Python identifier for generated test names."""
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", (name or "").strip()).strip("_").lower()
    if not cleaned:
        return fallback
    if cleaned[0].isdigit():
        cleaned = f"t_{cleaned}"
    return cleaned if PYTHON_IDENTIFIER_RE.match(cleaned) else fallback


def parse_safe_python_literal(raw_text: str) -> tuple[bool, Any, str]:
    """Parse a user-supplied literal value using ast.literal_eval without code execution."""
    text = (raw_text or "").strip()
    if text == "":
        return True, "", ""
    if text == "None":
        return True, None, ""
    if text == "True":
        return True, True, ""
    if text == "False":
        return True, False, ""
    try:
        value = ast.literal_eval(text)
        return True, value, ""
    except (SyntaxError, ValueError):
        # Also allow bare JSON object/array fallback or raw string
        try:
            value = json.loads(text)
            return True, value, ""
        except json.JSONDecodeError:
            return True, text, ""


def validate_scenario_fields(category: str, status: str, priority: str) -> tuple[bool, str]:
    """Verify test case category, status, and priority values."""
    if category not in SCENARIO_CATEGORIES:
        return False, f"Unsupported scenario category '{category}'."
    if status not in SCENARIO_STATUSES:
        return False, f"Unsupported scenario status '{status}'."
    if priority not in ("high", "medium", "low"):
        return False, f"Unsupported priority '{priority}'."
    return True, ""
