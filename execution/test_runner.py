"""High-level isolated Pytest runner orchestrator."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from execution.execution_result_parser import parse_pytest_output
from execution.pytest_executor import execute_pytest_in_sandbox
from execution.result_analyzer import analyze_execution_results


class TestRunner:
    """Runs generated Pytest code inside a restricted temporary sandbox and returns structured results."""

    __test__ = False

    def run_suite(
        self,
        project_root: str | Path,
        test_code: str,
        run_label: str = "Isolated Pytest Run",
        timeout_seconds: int = 15,
    ) -> dict[str, Any]:
        raw = execute_pytest_in_sandbox(
            project_root=project_root,
            test_code=test_code,
            timeout_seconds=timeout_seconds,
        )
        parsed = parse_pytest_output(raw["stdout"], raw["stderr"])
        analyzed = analyze_execution_results(parsed, timed_out=raw["timed_out"])

        combined_output = raw["stdout"]
        if raw["stderr"]:
            combined_output = f"{combined_output}\n--- STDERR ---\n{raw['stderr']}".strip()

        return {
            "run_label": run_label,
            "status": analyzed["status"],
            "total_tests": analyzed["total_tests"],
            "passed_tests": analyzed["passed_tests"],
            "failed_tests": analyzed["failed_tests"],
            "skipped_tests": analyzed["skipped_tests"],
            "error_tests": analyzed["error_tests"],
            "duration_seconds": raw["duration_seconds"],
            "raw_output": combined_output,
            "results": analyzed["results"],
            "dynamic_coverage": raw.get("dynamic_coverage"),
        }
