"""Deep traceability and coverage gap auditor across functions, scenarios, and runs."""

from __future__ import annotations

from typing import Any

from coverage.function_coverage import index_active_test_cases
from utils.helpers import loads_json


def audit_function_gaps(
    functions: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
) -> dict[str, Any]:
    """Audit each non-constructor function for scenario category diversity and branch coverage."""
    testable, tests_by_fn = index_active_test_cases(functions, test_cases)
    items: list[dict[str, Any]] = []
    critical_gaps = 0

    for fn in testable:
        fn_id = int(fn["id"])
        linked = tests_by_fn.get(fn_id, [])
        categories = sorted({str(tc.get("category", "positive")) for tc in linked})
        branches = loads_json(fn.get("branches") or fn.get("branches_json"))
        exceptions = loads_json(fn.get("exceptions") or fn.get("exceptions_json"))
        missing_flags: list[str] = []
        if not linked:
            missing_flags.append("no_scenarios")
        if exceptions and "exception" not in categories:
            missing_flags.append("missing_exception_case")
        if len(branches) >= 3 and "branch" not in categories and len(linked) < len(branches):
            missing_flags.append("under_branched")

        severity = "critical" if ("no_scenarios" in missing_flags and int(fn.get("cyclomatic_complexity", 1)) >= 4) else ("high" if missing_flags else "ok")
        if severity in ("critical", "high"):
            critical_gaps += 1

        items.append(
            {
                "function_id": fn_id,
                "qualified_name": fn["qualified_name"],
                "scenario_count": len(linked),
                "categories": categories,
                "missing_flags": missing_flags,
                "severity": severity,
            }
        )

    clean_count = sum(1 for item in items if item["severity"] == "ok")
    compliance_pct = round((clean_count / len(items)) * 100.0, 1) if items else 100.0
    severity_counts = {"critical": 0, "high": 0, "ok": 0}
    for item in items:
        severity_counts[item["severity"]] = severity_counts.get(item["severity"], 0) + 1
    return {
        "total_functions": len(items),
        "clean_functions": clean_count,
        "functions_with_gaps": critical_gaps,
        "compliance_pct": compliance_pct,
        "severity_counts": severity_counts,
        "items": items,
    }


def build_gap_audit_report(
    project: dict[str, Any],
    functions: list[dict[str, Any]],
    test_cases: list[dict[str, Any]],
    executions: list[dict[str, Any]],
) -> dict[str, Any]:
    """Combine structural scenario gap audit with latest execution stability signals."""
    audit = audit_function_gaps(functions, test_cases)
    failed_runs = sum(1 for ex in executions if int(ex.get("failed_tests", 0)) > 0 or int(ex.get("error_tests", 0)) > 0)
    return {
        "project_id": project["id"],
        "project_name": project["name"],
        "execution_runs": len(executions),
        "runs_with_failures": failed_runs,
        **audit,
    }
