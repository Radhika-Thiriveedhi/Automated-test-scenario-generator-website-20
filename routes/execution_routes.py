"""Isolated Pytest execution dashboard, run trigger, and failure inspection routes."""

from __future__ import annotations

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from database.db import get_db
from models.project_model import ProjectModel
from models.test_suite_model import TestSuiteModel
from services.test_execution_service import execute_project_tests, get_execution_overview
from utils.helpers import loads_json


execution_bp = Blueprint("execution", __name__)


@execution_bp.route("/execution")
def execution_dashboard():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    projects = ProjectModel.list_all(conn)
    overview = get_execution_overview(conn, project_id)
    return render_template(
        "execution/execution_dashboard.html",
        projects=projects,
        selected_project_id=project_id,
        executions=overview["executions"],
        summary=overview["summary"],
    )


@execution_bp.route("/execution/run/<int:project_id>", methods=["POST"])
def run_project_tests(project_id: int):
    conn = get_db()
    only_approved = request.form.get("scope", "approved") == "approved"
    try:
        outcome = execute_project_tests(
            conn,
            project_id=project_id,
            generated_tests_dir=current_app.config["GENERATED_TESTS_FOLDER"],
            only_approved=only_approved,
            timeout_seconds=current_app.config["EXECUTION_TIMEOUT_SECONDS"],
        )
        flash(
            f"Pytest completed in {outcome['duration_seconds']}s: "
            f"{outcome['passed_tests']} passed, {outcome['failed_tests']} failed.",
            "success" if outcome["status"] == "passed" else "warning",
        )
        return redirect(url_for("execution.execution_results", execution_id=outcome["execution_id"]))
    except Exception as exc:
        flash(f"Isolated execution failed: {exc}", "danger")
        return redirect(url_for("execution.execution_dashboard", project_id=project_id))


@execution_bp.route("/execution/results/<int:execution_id>")
def execution_results(execution_id: int):
    conn = get_db()
    execution = TestSuiteModel.get_execution_by_id(conn, execution_id)
    if not execution:
        abort(404)
    results = loads_json(execution.get("results_json"), [])
    return render_template("execution/execution_results.html", execution=execution, results=results)


@execution_bp.route("/execution/failed")
def failed_tests():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    projects = ProjectModel.list_all(conn)
    executions = TestSuiteModel.list_executions(conn, project_id)
    failures: list[dict] = []
    for ex in executions:
        for item in loads_json(ex.get("results_json"), []):
            if item.get("outcome") in ("failed", "error"):
                failures.append(
                    {
                        **item,
                        "execution_id": ex["id"],
                        "project_name": ex["project_name"],
                        "executed_at": ex["executed_at"],
                    }
                )
    return render_template(
        "execution/failed_tests.html",
        projects=projects,
        selected_project_id=project_id,
        failures=failures,
    )
