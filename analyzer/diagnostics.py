"""Project diagnostic scorecard for TestForge AST complexity and test readiness."""

from __future__ import annotations

from typing import Any

from utils.helpers import loads_json


def compute_function_diagnostic_stats(functions: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize cyclomatic complexity, maintainability index, and exception hazards."""
    testable = [fn for fn in functions if fn.get("name") != "__init__"]
    if not testable:
        return {
            "function_count": 0,
            "avg_complexity": 0.0,
            "max_complexity": 0,
            "avg_maintainability": 100.0,
            "high_complexity_count": 0,
            "exception_hazard_count": 0,
            "boundary_count": 0,
        }

    complexities = [int(fn.get("cyclomatic_complexity", 1) or 1) for fn in testable]
    mis = [float(fn.get("maintainability_index", 100.0) or 100.0) for fn in testable]
    high_cx = sum(1 for c in complexities if c >= 6)
    exc_hazards = sum(len(loads_json(fn.get("exceptions") or fn.get("exceptions_json"))) for fn in testable)
    boundaries = sum(len(loads_json(fn.get("boundaries") or fn.get("boundaries_json"))) for fn in testable)

    return {
        "function_count": len(testable),
        "avg_complexity": round(sum(complexities) / len(testable), 2),
        "max_complexity": max(complexities),
        "avg_maintainability": round(sum(mis) / len(testable), 2),
        "high_complexity_count": high_cx,
        "exception_hazard_count": exc_hazards,
        "boundary_count": boundaries,
    }
