"""Source analysis overview, conditions, Radon complexity, and comparison routes."""

from __future__ import annotations

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from database.db import get_db
from models.project_model import ProjectModel
from services.code_analysis_service import analyze_and_persist_project
from services.function_service import list_analysis_overview


analysis_bp = Blueprint("analysis", __name__)


@analysis_bp.route("/analysis")
def analysis_overview():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    projects = ProjectModel.list_all(conn)
    overview = list_analysis_overview(conn, project_id)

    testable = [f for f in overview["functions"] if f.get("name") != "__init__"]
    avg_cc = (
        round(sum(float(f.get("cyclomatic_complexity", 1)) for f in testable) / len(testable), 2)
        if testable
        else 1.0
    )
    avg_mi = (
        round(sum(float(f.get("maintainability_index", 100)) for f in testable) / len(testable), 1)
        if testable
        else 100.0
    )

    return render_template(
        "analysis/analysis_overview.html",
        projects=projects,
        selected_project_id=project_id,
        overview=overview,
        stats={
            "functions": len(testable),
            "classes": len(overview["classes"]),
            "parameters": len(overview["parameters"]),
            "conditions": len(overview["conditions"]),
            "avg_complexity": avg_cc,
            "avg_maintainability": avg_mi,
        },
    )


@analysis_bp.route("/analysis/conditions")
def conditions_view():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    projects = ProjectModel.list_all(conn)
    overview = list_analysis_overview(conn, project_id)
    return render_template(
        "analysis/conditions.html",
        projects=projects,
        selected_project_id=project_id,
        conditions=overview["conditions"],
    )


@analysis_bp.route("/analysis/complexity")
def complexity_view():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    projects = ProjectModel.list_all(conn)
    overview = list_analysis_overview(conn, project_id)
    ranked = [f for f in overview["complexity_ranked"] if f.get("name") != "__init__"]
    return render_template(
        "analysis/complexity.html",
        projects=projects,
        selected_project_id=project_id,
        functions=ranked,
    )


@analysis_bp.route("/analysis/<int:project_id>/run", methods=["POST"])
def run_project_analysis(project_id: int):
    conn = get_db()
    analyze_and_persist_project(
        conn,
        project_id=project_id,
        generated_tests_dir=current_app.config["GENERATED_TESTS_FOLDER"],
        note="Manual AST re-analysis run",
    )
    flash("AST analysis and test scenario refresh finished.", "success")
    return redirect(url_for("analysis.analysis_overview", project_id=project_id))
