"""Test cases review, inline editing, deduplication, and downloadable Pytest suite routes."""

from __future__ import annotations

from pathlib import Path
from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)

from database.db import get_db
from models.function_model import FunctionModel
from models.project_model import ProjectModel
from models.test_case_model import TestCaseModel
from models.test_suite_model import TestSuiteModel
from services.coverage_service import recalculate_coverage_and_recommendations
from services.test_case_service import get_test_quality_metrics, update_test_case_scenario
from services.test_generation_service import rebuild_pytest_suite_file
from utils.constants import SCENARIO_CATEGORIES, SCENARIO_STATUSES
from utils.helpers import loads_json


test_case_bp = Blueprint("test_cases", __name__)


@test_case_bp.route("/test-cases")
def list_test_cases():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    category = request.args.get("category", "").strip() or None
    status = request.args.get("status", "").strip() or None

    projects = ProjectModel.list_all(conn)
    cases = TestCaseModel.list_by_project(conn, project_id, category=category, status=status)
    functions = [f for f in FunctionModel.list_by_project(conn, project_id) if f.get("name") != "__init__"]
    quality = get_test_quality_metrics(cases)

    return render_template(
        "test_cases/test_cases.html",
        projects=projects,
        selected_project_id=project_id,
        selected_category=category,
        selected_status=status,
        test_cases=cases,
        functions=functions,
        quality=quality,
        categories=SCENARIO_CATEGORIES,
        statuses=SCENARIO_STATUSES,
    )


@test_case_bp.route("/test-cases/scenarios")
def generated_scenarios():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    projects = ProjectModel.list_all(conn)
    selected_id = project_id or (projects[0]["id"] if projects else None)
    cases = TestCaseModel.list_by_project(conn, selected_id) if selected_id else []
    functions = (
        [f for f in FunctionModel.list_by_project(conn, selected_id) if f.get("name") != "__init__"]
        if selected_id
        else []
    )
    return render_template(
        "test_cases/generated_scenarios.html",
        projects=projects,
        selected_project_id=selected_id,
        test_cases=cases,
        functions=functions,
    )


@test_case_bp.route("/test-cases/<int:test_case_id>")
def test_case_details(test_case_id: int):
    conn = get_db()
    tc = TestCaseModel.get_by_id(conn, test_case_id)
    if not tc:
        abort(404)
    tc["covered_branches"] = loads_json(tc.get("covered_branches_json"), [])
    return render_template("test_cases/test_case_details.html", tc=tc)


@test_case_bp.route("/test-cases/<int:test_case_id>/edit", methods=["GET", "POST"])
def edit_test_case(test_case_id: int):
    conn = get_db()
    tc = TestCaseModel.get_by_id(conn, test_case_id)
    if not tc:
        abort(404)

    if request.method == "POST":
        update_test_case_scenario(
            conn,
            test_case_id=test_case_id,
            title=request.form.get("title", ""),
            category=request.form.get("category", tc["category"]),
            raw_args=request.form.get("input_args", tc["input_args_json"]),
            raw_kwargs=request.form.get("input_kwargs", tc["input_kwargs_json"]),
            expected_value_raw=request.form.get("expected_value", ""),
            expected_exception=request.form.get("expected_exception", ""),
            actual_behavior_note=request.form.get("actual_behavior_note", ""),
            priority=request.form.get("priority", tc["priority"]),
            status=request.form.get("status", "edited"),
            rationale=request.form.get("rationale", ""),
        )
        recalculate_coverage_and_recommendations(conn, int(tc["project_id"]))
        rebuild_pytest_suite_file(
            conn,
            project_id=int(tc["project_id"]),
            generated_tests_dir=current_app.config["GENERATED_TESTS_FOLDER"],
            only_approved=False,
        )
        flash("Updated scenario inputs, expected outcome, and Pytest assertion.", "success")
        return redirect(url_for("test_cases.test_case_details", test_case_id=test_case_id))

    return render_template(
        "test_cases/edit_test_case.html",
        tc=tc,
        categories=SCENARIO_CATEGORIES,
        statuses=SCENARIO_STATUSES,
    )


@test_case_bp.route("/test-cases/<int:test_case_id>/status", methods=["POST"])
def update_status(test_case_id: int):
    conn = get_db()
    tc = TestCaseModel.get_by_id(conn, test_case_id)
    if not tc:
        if request.is_json:
            return jsonify({"error": "Not found"}), 404
        abort(404)

    new_status = request.form.get("status") or (request.json or {}).get("status", "approved")
    if new_status not in SCENARIO_STATUSES:
        new_status = "approved"
    TestCaseModel.update_status(conn, test_case_id, new_status)
    recalculate_coverage_and_recommendations(conn, int(tc["project_id"]))

    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
        return jsonify({"ok": True, "id": test_case_id, "status": new_status})

    flash(f"Scenario marked as {new_status}.", "success")
    return redirect(request.referrer or url_for("test_cases.list_test_cases", project_id=tc["project_id"]))


@test_case_bp.route("/test-cases/bulk-approve", methods=["POST"])
def bulk_approve():
    conn = get_db()
    project_id = request.form.get("project_id", type=int)
    if not project_id:
        flash("Select a project first to bulk-approve draft scenarios.", "warning")
        return redirect(url_for("test_cases.list_test_cases"))
    count = TestCaseModel.bulk_approve(conn, project_id)
    recalculate_coverage_and_recommendations(conn, project_id)
    rebuild_pytest_suite_file(
        conn,
        project_id=project_id,
        generated_tests_dir=current_app.config["GENERATED_TESTS_FOLDER"],
        only_approved=True,
    )
    flash(f"Approved {count} draft/edited scenario(s) and updated Pytest suite.", "success")
    return redirect(url_for("test_cases.list_test_cases", project_id=project_id))


@test_case_bp.route("/test-cases/deduplicate", methods=["POST"])
def deduplicate():
    conn = get_db()
    project_id = request.form.get("project_id", type=int)
    if not project_id:
        flash("Select a project first to remove duplicate scenarios.", "warning")
        return redirect(url_for("test_cases.list_test_cases"))
    removed = TestCaseModel.remove_duplicates(conn, project_id)
    flash(f"Removed {removed} duplicate test scenario(s).", "success")
    return redirect(url_for("test_cases.list_test_cases", project_id=project_id))


@test_case_bp.route("/test-cases/<int:test_case_id>/delete", methods=["POST"])
def delete_test_case(test_case_id: int):
    conn = get_db()
    tc = TestCaseModel.get_by_id(conn, test_case_id)
    if not tc:
        abort(404)
    pid = int(tc["project_id"])
    TestCaseModel.delete(conn, test_case_id)
    recalculate_coverage_and_recommendations(conn, pid)
    flash("Deleted scenario.", "warning")
    return redirect(url_for("test_cases.list_test_cases", project_id=pid))


@test_case_bp.route("/test-suites")
def list_test_suites():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    projects = ProjectModel.list_all(conn)
    suites = TestSuiteModel.list_suites(conn, project_id)
    return render_template(
        "test_cases/test_suites.html",
        projects=projects,
        selected_project_id=project_id,
        suites=suites,
    )


@test_case_bp.route("/test-suites/<int:suite_id>/download")
def download_suite(suite_id: int):
    conn = get_db()
    suite = TestSuiteModel.get_suite_by_id(conn, suite_id)
    if not suite:
        abort(404)
    fpath = Path(suite["file_path"])
    if fpath.exists():
        return send_file(str(fpath), as_attachment=True, download_name=fpath.name)
    return Response(
        suite["code_preview"],
        mimetype="text/x-python",
        headers={"Content-Disposition": f'attachment; filename="test_suite_{suite_id}.py"'},
    )
