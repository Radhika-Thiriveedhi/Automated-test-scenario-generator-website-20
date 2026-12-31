"""Test scenario generation, custom input builder, and Pytest suite synthesis routes."""

from __future__ import annotations

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from database.db import get_db
from models.function_model import FunctionModel
from models.project_model import ProjectModel
from models.test_case_model import TestCaseModel
from services.code_analysis_service import analyze_and_persist_project
from services.coverage_service import recalculate_coverage_and_recommendations
from services.test_generation_service import create_custom_test_case, rebuild_pytest_suite_file


generation_bp = Blueprint("generation", __name__)


@generation_bp.route("/generate", methods=["GET", "POST"])
@generation_bp.route("/generate/<int:project_id>", methods=["GET", "POST"])
def generate_scenarios(project_id: int | None = None):
    conn = get_db()
    projects = ProjectModel.list_all(conn)
    selected_id = project_id or request.args.get("project_id", type=int) or (projects[0]["id"] if projects else None)

    if request.method == "POST" and selected_id:
        only_approved = request.form.get("only_approved") == "1"
        if request.form.get("regenerate_all") == "1":
            analyze_and_persist_project(
                conn,
                project_id=selected_id,
                generated_tests_dir=current_app.config["GENERATED_TESTS_FOLDER"],
                note="Regenerated scenarios from Generation Studio",
            )
            flash("Regenerated test scenarios and refreshed Pytest template.", "success")
        else:
            rebuild_pytest_suite_file(
                conn,
                project_id=selected_id,
                generated_tests_dir=current_app.config["GENERATED_TESTS_FOLDER"],
                only_approved=only_approved,
            )
            flash("Rebuilt Pytest module from your reviewed test cases.", "success")
        return redirect(url_for("test_cases.generated_scenarios", project_id=selected_id))

    functions = FunctionModel.list_by_project(conn, selected_id) if selected_id else []
    test_cases = TestCaseModel.list_by_project(conn, selected_id) if selected_id else []

    return render_template(
        "test_cases/generated_scenarios.html",
        projects=projects,
        selected_project_id=selected_id,
        functions=[f for f in functions if f.get("name") != "__init__"],
        test_cases=test_cases,
    )


@generation_bp.route("/generate/custom", methods=["POST"])
def create_custom_scenario():
    conn = get_db()
    function_id = request.form.get("function_id", type=int)
    if not function_id:
        flash("Select a target function for your custom test scenario.", "danger")
        return redirect(url_for("test_cases.list_test_cases"))

    fn = FunctionModel.get_by_id(conn, function_id)
    if not fn:
        abort(404)

    tc_id = create_custom_test_case(
        conn,
        function_id=function_id,
        title=request.form.get("title", ""),
        raw_args=request.form.get("input_args", "[]"),
        raw_kwargs=request.form.get("input_kwargs", "{}"),
        expected_value_raw=request.form.get("expected_value", ""),
        expected_exception=request.form.get("expected_exception", ""),
        category=request.form.get("category", "custom"),
        priority=request.form.get("priority", "high"),
        rationale=request.form.get("rationale", ""),
    )
    recalculate_coverage_and_recommendations(conn, int(fn["project_id"]))
    rebuild_pytest_suite_file(
        conn,
        project_id=int(fn["project_id"]),
        generated_tests_dir=current_app.config["GENERATED_TESTS_FOLDER"],
        only_approved=False,
    )
    flash("Added custom scenario and updated Pytest suite.", "success")
    return redirect(url_for("test_cases.test_case_details", test_case_id=tc_id))
