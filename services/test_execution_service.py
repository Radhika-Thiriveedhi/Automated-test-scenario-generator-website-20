"""Isolated Pytest execution service that runs approved tests and refreshes dynamic coverage."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from execution.execution_summary import build_execution_summary
from execution.test_runner import TestRunner
from models.project_model import ProjectModel
from models.test_suite_model import TestSuiteModel
from services.coverage_service import recalculate_coverage_and_recommendations
from services.test_generation_service import rebuild_pytest_suite_file


def execute_project_tests(
    conn: sqlite3.Connection,
    project_id: int,
    generated_tests_dir: Path,
    only_approved: bool = True,
    timeout_seconds: int = 15,
) -> dict[str, Any]:
    """Synthesize suite from approved/edited scenarios, run in isolated sandbox, and save results."""
    project = ProjectModel.get_by_id(conn, project_id)
    if not project:
        raise ValueError(f"Project {project_id} not found.")
    if not project.get("root_path") or not Path(project["root_path"]).exists():
        raise FileNotFoundError("Project source directory missing on disk.")

    suite_id, _suite_path, suite_code = rebuild_pytest_suite_file(
        conn,
        project_id=project_id,
        generated_tests_dir=generated_tests_dir,
        only_approved=only_approved,
    )

    runner = TestRunner()
    label = f"{project['name']} ({'Approved Only' if only_approved else 'All Scenarios'})"
    run_result = runner.run_suite(
        project_root=project["root_path"],
        test_code=suite_code,
        run_label=label,
        timeout_seconds=timeout_seconds,
    )

    exec_id = TestSuiteModel.create_execution(
        conn,
        {
            "project_id": project_id,
            "suite_id": suite_id,
            **run_result,
        },
    )

    # Refresh project coverage using real dynamic coverage.py measurements from the sandbox run!
    recalculate_coverage_and_recommendations(
        conn,
        project_id=project_id,
        dynamic_coverage=run_result.get("dynamic_coverage"),
    )

    return {"execution_id": exec_id, **run_result}


def get_execution_overview(
    conn: sqlite3.Connection, project_id: int | None = None
) -> dict[str, Any]:
    """Load execution history and Pandas-aggregated pass-rate summary."""
    executions = TestSuiteModel.list_executions(conn, project_id)
    summary = build_execution_summary(executions)
    return {"executions": executions, "summary": summary}
