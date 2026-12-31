"""Failure classification and diagnostic analyzer for Pytest run results."""

from __future__ import annotations

from typing import Any


def _classify_failure(detail: str) -> str:
    text = detail or ""
    if "DID NOT RAISE" in text:
        return "Expected Exception Not Raised"
    if "AssertionError" in text:
        return "Return Value Mismatch"
    if "ZeroDivisionError" in text:
        return "Unhandled ZeroDivisionError"
    if "TypeError" in text:
        return "Type Validation Error"
    if "ImportError" in text or "ModuleNotFoundError" in text:
        return "Import / Module Resolution Error"
    return "Runtime Exception"


def analyze_execution_results(parsed: dict[str, Any], timed_out: bool = False) -> dict[str, Any]:
    """Enrich parsed Pytest outcomes with diagnostic failure categories and overall status."""
    enriched_results: list[dict[str, Any]] = []
    for item in parsed.get("results", []):
        category = ""
        if item["outcome"] in ("failed", "error"):
            category = _classify_failure(item.get("failure_detail", ""))
        enriched_results.append({**item, "failure_category": category})

    total = parsed.get("total_tests", 0)
    passed = parsed.get("passed_tests", 0)
    failed = parsed.get("failed_tests", 0)
    errors = parsed.get("error_tests", 0)

    if timed_out or errors > 0 and total == 0:
        status = "error"
    elif failed == 0 and errors == 0 and total > 0:
        status = "passed"
    elif passed > 0 and (failed > 0 or errors > 0):
        status = "partial"
    elif total == 0:
        status = "error"
    else:
        status = "failed"

    return {
        "status": status,
        "results": enriched_results,
        "total_tests": total,
        "passed_tests": passed,
        "failed_tests": failed,
        "error_tests": errors,
        "skipped_tests": parsed.get("skipped_tests", 0),
    }
