"""Coordinator for project-wide static and dynamic test coverage evaluation."""

from __future__ import annotations

from typing import Any

from coverage.branch_coverage import compute_branch_coverage
from coverage.coverage_calculator import calculate_overall_coverage
from coverage.coverage_reporter import build_coverage_report_payload
from coverage.function_coverage import compute_function_coverage
from coverage.line_coverage import compute_line_coverage
from coverage.missing_test_detector import detect_missing_tests


class CoverageAnalyzer:
    """Computes function, branch, line, and gap metrics for a TestForge project."""

    def analyze(
        self,
        functions: list[dict[str, Any]],
        test_cases: list[dict[str, Any]],
        dynamic_coverage: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run full coverage pipeline and return structured metrics and gap report."""
        fn_cov = compute_function_coverage(functions, test_cases)
        branch_cov = compute_branch_coverage(functions, test_cases)
        line_cov = compute_line_coverage(functions, branch_cov, dynamic_coverage=dynamic_coverage)
        overall = calculate_overall_coverage(fn_cov, branch_cov, line_cov)
        gaps = detect_missing_tests(functions, test_cases, branch_cov)
        return build_coverage_report_payload(fn_cov, branch_cov, line_cov, overall, gaps)
