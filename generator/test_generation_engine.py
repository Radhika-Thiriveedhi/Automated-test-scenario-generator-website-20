"""High-level test generation orchestrator combining scenario creation, Pandas analytics, and Pytest output."""

from __future__ import annotations

import ast
from typing import Any

import pandas as pd

from generator.pytest_generator import render_pytest_module
from generator.test_scenario_generator import TestScenarioGenerator


class TestGenerationEngine:
    """Coordinates test scenario synthesis and Pytest template assembly for a project."""

    __test__ = False

    def __init__(self) -> None:
        self.scenario_generator = TestScenarioGenerator()

    def generate_for_project(
        self,
        project_name: str,
        functions: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Generate scenarios across all functions in a project and synthesize Pytest code."""
        init_defaults_by_class: dict[str, dict[str, Any]] = {}
        init_params_by_class: dict[str, list[dict[str, Any]]] = {}

        # Gather class __init__ defaults so class method scenarios can resolve self.* attributes
        for fn in functions:
            if fn.get("is_method") and fn.get("name") == "__init__" and fn.get("class_name"):
                cls_key = f"{fn.get('relative_path', '')}::{fn['class_name']}"
                init_params_by_class[cls_key] = fn.get("parameters", [])
                defaults: dict[str, Any] = {}
                for p in fn.get("parameters", []):
                    if p.get("has_default"):
                        try:
                            defaults[p["name"]] = ast.literal_eval(p["default_value"])
                        except Exception:
                            pass
                init_defaults_by_class[cls_key] = defaults

        all_scenarios: list[dict[str, Any]] = []
        functions_by_id: dict[int, dict[str, Any]] = {}

        for idx, fn in enumerate(functions):
            fn_id = int(fn.get("id", idx + 1))
            functions_by_id[fn_id] = fn
            cls_key = f"{fn.get('relative_path', '')}::{fn.get('class_name', '')}"
            self_defaults = init_defaults_by_class.get(cls_key)

            fn_scenarios = self.scenario_generator.generate_for_function(fn, self_defaults=self_defaults)
            for sc in fn_scenarios:
                sc["function_id"] = fn_id
                all_scenarios.append(sc)

        pytest_code = render_pytest_module(
            project_name=project_name,
            functions_by_id=functions_by_id,
            scenarios=all_scenarios,
            init_params_by_class=init_params_by_class,
            only_approved=False,
        )

        metrics = self._summarize_with_pandas(all_scenarios)
        return {
            "scenarios": all_scenarios,
            "pytest_code": pytest_code,
            "metrics": metrics,
            "init_params_by_class": init_params_by_class,
        }

    @staticmethod
    def _summarize_with_pandas(scenarios: list[dict[str, Any]]) -> dict[str, Any]:
        if not scenarios:
            return {
                "total": 0,
                "approved": 0,
                "draft": 0,
                "duplicates": 0,
                "avg_quality": 0.0,
                "by_category": {},
            }
        df = pd.DataFrame(scenarios)
        return {
            "total": int(len(df)),
            "approved": int((df["status"] == "approved").sum()),
            "draft": int((df["status"] == "draft").sum()),
            "duplicates": int(df["is_duplicate"].sum()),
            "avg_quality": round(float(df["assertion_quality_score"].mean()), 1),
            "by_category": {str(k): int(v) for k, v in df["category"].value_counts().to_dict().items()},
        }
