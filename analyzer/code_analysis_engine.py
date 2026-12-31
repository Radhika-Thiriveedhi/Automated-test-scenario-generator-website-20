"""Project-wide static AST analysis orchestrator using Radon and Pandas."""

from __future__ import annotations

from typing import Any

import pandas as pd

from analyzer.complexity_analyzer import analyze_module_complexity
from analyzer.function_analyzer import analyze_function


class CodeAnalysisEngine:
    """Orchestrates static AST and complexity analysis across a scanned project."""

    def analyze_scan(self, scan_result: dict[str, Any]) -> dict[str, Any]:
        """Analyze every non-test file and function in a ScanEngine output."""
        analyzed_files: list[dict[str, Any]] = []
        all_functions: list[dict[str, Any]] = []

        for file_rec in scan_result.get("files", []):
            if file_rec.get("is_test_file") or not file_rec.get("syntax_valid"):
                analyzed_files.append({**file_rec, "module_complexity": {}})
                continue

            mod_complexity = analyze_module_complexity(file_rec.get("content", ""))
            analyzed_funcs = []
            for fn_rec in file_rec.get("functions", []):
                analyzed_fn = analyze_function(fn_rec, mod_complexity)
                analyzed_fn["relative_path"] = file_rec["relative_path"]
                analyzed_funcs.append(analyzed_fn)
                all_functions.append(analyzed_fn)

            analyzed_files.append(
                {
                    **file_rec,
                    "functions": analyzed_funcs,
                    "module_complexity": mod_complexity,
                }
            )

        summary = self._compute_pandas_summary(all_functions, analyzed_files)
        return {
            "files": analyzed_files,
            "functions": all_functions,
            "existing_test_functions": scan_result.get("existing_test_functions", []),
            "summary": summary,
        }

    @staticmethod
    def _compute_pandas_summary(
        functions: list[dict[str, Any]],
        files: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if not functions:
            return {
                "total_files": len(files),
                "total_functions": 0,
                "total_conditions": 0,
                "total_branches": 0,
                "total_exceptions": 0,
                "avg_complexity": 1.0,
                "max_complexity": 1,
                "avg_maintainability": 100.0,
                "high_risk_functions": 0,
            }

        df = pd.DataFrame(
            [
                {
                    "complexity": fn["cyclomatic_complexity"],
                    "maintainability": fn["maintainability_index"],
                    "conditions": fn["condition_count"],
                    "branches": fn["branch_count"],
                    "exceptions": fn["exception_count"],
                    "risk": fn["risk_level"],
                }
                for fn in functions
            ]
        )

        return {
            "total_files": len(files),
            "total_functions": int(len(df)),
            "total_conditions": int(df["conditions"].sum()),
            "total_branches": int(df["branches"].sum()),
            "total_exceptions": int(df["exceptions"].sum()),
            "avg_complexity": round(float(df["complexity"].mean()), 2),
            "max_complexity": int(df["complexity"].max()),
            "avg_maintainability": round(float(df["maintainability"].mean()), 2),
            "high_risk_functions": int(df["risk"].isin(["High", "Critical"]).sum()),
        }
