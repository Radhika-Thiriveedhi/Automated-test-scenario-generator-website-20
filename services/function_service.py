"""Query and comparison service for functions, classes, parameters, conditions, and complexity."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from models.class_model import ClassModel
from models.function_model import FunctionModel
from models.parameter_model import ParameterModel
from models.project_model import ProjectModel
from models.test_case_model import TestCaseModel


def _loads(raw: Any, default: Any = None) -> Any:
    if raw is None:
        return [] if default is None else default
    if isinstance(raw, (list, dict)):
        return raw
    try:
        return json.loads(raw)
    except Exception:
        return [] if default is None else default


def get_function_detail_bundle(
    conn: sqlite3.Connection, function_id: int
) -> dict[str, Any] | None:
    """Return full function metadata, parsed AST JSON fields, parameters, and linked tests."""
    fn = FunctionModel.get_by_id(conn, function_id)
    if not fn:
        return None
    params = ParameterModel.list_by_function(conn, function_id)
    for pr in params:
        pr["constraints"] = _loads(pr.get("constraints_json"), [])

    tests = TestCaseModel.list_by_function(conn, function_id)
    return {
        "function": {
            **fn,
            "decorators": _loads(fn.get("decorators_json"), []),
            "conditions": _loads(fn.get("conditions_json"), []),
            "branches": _loads(fn.get("branches_json"), []),
            "loops": _loads(fn.get("loops_json"), []),
            "exceptions": _loads(fn.get("exceptions_json"), []),
            "boundaries": _loads(fn.get("boundaries_json"), []),
            "returns": _loads(fn.get("returns_json"), []),
        },
        "parameters": params,
        "test_cases": tests,
    }


def list_analysis_overview(
    conn: sqlite3.Connection, project_id: int | None = None
) -> dict[str, Any]:
    """Assemble overview metrics across projects, classes, functions, conditions, and complexity."""
    functions = FunctionModel.list_by_project(conn, project_id)
    classes = ClassModel.list_by_project(conn, project_id)
    parameters = ParameterModel.list_all(conn, project_id)

    all_conditions: list[dict[str, Any]] = []
    for fn in functions:
        for cond in _loads(fn.get("conditions_json"), []):
            all_conditions.append(
                {
                    **cond,
                    "function_id": fn["id"],
                    "qualified_name": fn["qualified_name"],
                    "relative_path": fn["relative_path"],
                    "project_name": fn["project_name"],
                }
            )

    high_complexity = sorted(
        functions, key=lambda f: f.get("cyclomatic_complexity", 1), reverse=True
    )

    return {
        "functions": functions,
        "classes": classes,
        "parameters": parameters,
        "conditions": all_conditions,
        "complexity_ranked": high_complexity,
    }


def compare_history_snapshots(
    conn: sqlite3.Connection,
    left_id: int,
    right_id: int,
) -> dict[str, Any] | None:
    """Compare two analysis history snapshots side-by-side (Test Case & Version Comparison)."""
    left = ProjectModel.get_history_by_id(conn, left_id)
    right = ProjectModel.get_history_by_id(conn, right_id)
    if not left or not right:
        return None

    left_snap = _loads(left.get("snapshot_json"), {})
    right_snap = _loads(right.get("snapshot_json"), {})

    left_fns = {f["qualified_name"]: f for f in left_snap.get("functions", [])}
    right_fns = {f["qualified_name"]: f for f in right_snap.get("functions", [])}

    all_names = sorted(set(left_fns.keys()) | set(right_fns.keys()))
    diffs: list[dict[str, Any]] = []
    for name in all_names:
        l_item = left_fns.get(name)
        r_item = right_fns.get(name)
        if l_item and not r_item:
            status = "Removed"
        elif r_item and not l_item:
            status = "Added"
        elif (
            l_item["complexity"] != r_item["complexity"]
            or l_item["branch_count"] != r_item["branch_count"]
        ):
            status = "Modified"
        else:
            status = "Unchanged"
        diffs.append(
            {
                "qualified_name": name,
                "status": status,
                "left_complexity": l_item["complexity"] if l_item else None,
                "right_complexity": r_item["complexity"] if r_item else None,
                "left_branches": l_item["branch_count"] if l_item else None,
                "right_branches": r_item["branch_count"] if r_item else None,
            }
        )

    return {
        "left": left,
        "right": right,
        "function_diffs": diffs,
        "delta_scenarios": int(right["scenarios_generated"]) - int(left["scenarios_generated"]),
        "delta_coverage": round(float(right["coverage_pct"]) - float(left["coverage_pct"]), 1),
        "delta_complexity": round(float(right["avg_complexity"]) - float(left["avg_complexity"]), 2),
    }
