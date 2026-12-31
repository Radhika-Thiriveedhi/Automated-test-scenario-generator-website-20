"""Test scenario generation, Pytest suite synthesis, and custom input builder service."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from generator.assertion_generator import generate_assertion, score_assertion_quality
from generator.pytest_generator import render_pytest_module
from generator.test_generation_engine import TestGenerationEngine
from models.function_model import FunctionModel
from models.parameter_model import ParameterModel
from models.project_model import ProjectModel
from models.test_case_model import TestCaseModel
from models.test_suite_model import TestSuiteModel
from utils.file_handler import ensure_directory, sanitize_filename, write_text_safe
from utils.validators import parse_safe_python_literal, validate_identifier


def _hydrate_functions_from_db(
    conn: sqlite3.Connection, project_id: int
) -> list[dict[str, Any]]:
    """Rehydrate DB function rows with parsed parameters & AST findings for suite synthesis."""
    rows = FunctionModel.list_by_project(conn, project_id)
    hydrated: list[dict[str, Any]] = []
    for row in rows:
        params = ParameterModel.list_by_function(conn, int(row["id"]))
        for p in params:
            try:
                p["constraints"] = json.loads(p.get("constraints_json") or "[]")
            except Exception:
                p["constraints"] = []
        hydrated.append(
            {
                **row,
                "parameters": params,
                "decorators": json.loads(row.get("decorators_json") or "[]"),
                "conditions": json.loads(row.get("conditions_json") or "[]"),
                "branches": json.loads(row.get("branches_json") or "[]"),
                "loops": json.loads(row.get("loops_json") or "[]"),
                "exceptions": json.loads(row.get("exceptions_json") or "[]"),
                "boundaries": json.loads(row.get("boundaries_json") or "[]"),
                "returns": json.loads(row.get("returns_json") or "[]"),
            }
        )
    return hydrated


def generate_and_save_project_tests(
    conn: sqlite3.Connection,
    project_id: int,
    project_name: str,
    analyzed_functions: list[dict[str, Any]],
    generated_tests_dir: Path,
) -> dict[str, Any]:
    """Run TestGenerationEngine on analyzed functions and persist suite + test cases."""
    engine = TestGenerationEngine()
    result = engine.generate_for_project(project_name, analyzed_functions)

    ensure_directory(generated_tests_dir)
    suite_filename = f"test_{sanitize_filename(project_name.lower(), 'suite')}_{project_id}.py"
    suite_path = Path(generated_tests_dir) / suite_filename
    write_text_safe(suite_path, result["pytest_code"])

    suite_id = TestSuiteModel.create_suite(
        conn,
        project_id=project_id,
        name=f"{project_name} Suite",
        file_path=str(suite_path),
        scenario_count=result["metrics"]["total"],
        approved_count=result["metrics"]["approved"],
        code_preview=result["pytest_code"],
    )

    for sc in result["scenarios"]:
        TestCaseModel.create(
            conn,
            {
                **sc,
                "project_id": project_id,
                "suite_id": suite_id,
            },
        )

    return {"suite_id": suite_id, "suite_path": str(suite_path), **result}


def rebuild_pytest_suite_file(
    conn: sqlite3.Connection,
    project_id: int,
    generated_tests_dir: Path,
    only_approved: bool = False,
) -> tuple[int, str, str]:
    """Regenerate Pytest module from current DB scenarios (respecting user edits/approvals)."""
    project = ProjectModel.get_by_id(conn, project_id)
    if not project:
        raise ValueError(f"Project {project_id} not found.")

    functions = _hydrate_functions_from_db(conn, project_id)
    fn_by_id = {int(f["id"]): f for f in functions}
    init_params_by_class: dict[str, list[dict[str, Any]]] = {}
    for f in functions:
        if f.get("is_method") and f.get("name") == "__init__" and f.get("class_name"):
            cls_key = f"{f.get('relative_path', '')}::{f['class_name']}"
            init_params_by_class[cls_key] = f.get("parameters", [])

    scenarios = TestCaseModel.list_by_project(conn, project_id)
    code = render_pytest_module(
        project_name=project["name"],
        functions_by_id=fn_by_id,
        scenarios=scenarios,
        init_params_by_class=init_params_by_class,
        only_approved=only_approved,
    )

    ensure_directory(generated_tests_dir)
    suite_filename = f"test_{sanitize_filename(project['name'].lower(), 'suite')}_{project_id}.py"
    suite_path = Path(generated_tests_dir) / suite_filename
    write_text_safe(suite_path, code)

    approved_count = sum(1 for s in scenarios if s.get("status") in ("approved", "edited") and not s.get("is_duplicate"))
    suite_id = TestSuiteModel.create_suite(
        conn,
        project_id=project_id,
        name=f"{project['name']} ({'Approved' if only_approved else 'Full'} Suite)",
        file_path=str(suite_path),
        scenario_count=len(scenarios),
        approved_count=approved_count,
        code_preview=code,
    )
    return suite_id, str(suite_path), code


def create_custom_test_case(
    conn: sqlite3.Connection,
    function_id: int,
    title: str,
    raw_args: str,
    raw_kwargs: str,
    expected_value_raw: str,
    expected_exception: str,
    category: str = "custom",
    priority: str = "high",
    rationale: str = "",
) -> int:
    """Create a custom user-defined test scenario via the Custom Test Input Builder."""
    fn = FunctionModel.get_by_id(conn, function_id)
    if not fn:
        raise ValueError("Selected function does not exist.")

    from services._scenario_builder import build_manual_scenario_spec

    spec = build_manual_scenario_spec(
        fn,
        fn["name"],
        raw_args,
        raw_kwargs,
        expected_value_raw,
        expected_exception,
        category,
        default_behavior="Custom behavior verification",
    )

    test_fn_name = validate_identifier(f"test_{fn['name']}_custom_{title[:24]}")
    existing_suites = TestSuiteModel.list_suites(conn, int(fn["project_id"]))
    suite_id = existing_suites[0]["id"] if existing_suites else None

    row_payload = {**spec, "project_id": fn["project_id"], "function_id": function_id, "suite_id": suite_id, "title": title.strip() or f"Custom case for {fn['name']}", "test_function_name": test_fn_name, "category": category, "actual_behavior_note": "Created manually via Custom Test Input Builder.", "priority": priority, "status": "approved", "covered_branches": [], "rationale": rationale.strip() or "Engineer-defined test input scenario."}
    return TestCaseModel.create(conn, row_payload)
