"""Prioritized test-gap recommendations and one-click action routes."""

from __future__ import annotations

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from database.db import get_db
from models.coverage_model import CoverageModel
from models.project_model import ProjectModel
from services.coverage_service import recalculate_coverage_and_recommendations
from services.test_generation_service import create_custom_test_case, rebuild_pytest_suite_file


recommendation_bp = Blueprint("recommendations", __name__)


@recommendation_bp.route("/recommendations")
def list_recommendations():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    projects = ProjectModel.list_all(conn)
    recs = CoverageModel.list_recommendations(conn, project_id)
    return render_template(
        "recommendations/recommendations.html",
        projects=projects,
        selected_project_id=project_id,
        recommendations=recs,
    )


@recommendation_bp.route("/recommendations/<int:rec_id>/apply", methods=["POST"])
def apply_recommendation(rec_id: int):
    conn = get_db()
    rec = CoverageModel.get_recommendation_by_id(conn, rec_id)
    if not rec:
        abort(404)

    if rec.get("function_id"):
        create_custom_test_case(
            conn,
            function_id=int(rec["function_id"]),
            title=rec["title"][:80],
            raw_args="[]",
            raw_kwargs="{}",
            expected_value_raw="",
            expected_exception="",
            category="branch" if rec["category"] == "untested_branch" else "edge",
            priority="high" if rec["priority_label"] in ("critical", "high") else "medium",
            rationale=f"Generated from recommendation: {rec['description']}",
        )
        rebuild_pytest_suite_file(
            conn,
            project_id=int(rec["project_id"]),
            generated_tests_dir=current_app.config["GENERATED_TESTS_FOLDER"],
            only_approved=False,
        )

    CoverageModel.update_recommendation_status(conn, rec_id, "applied")
    recalculate_coverage_and_recommendations(conn, int(rec["project_id"]))
    flash("Created draft test scenario from recommendation.", "success")
    return redirect(url_for("recommendations.list_recommendations", project_id=rec["project_id"]))


@recommendation_bp.route("/recommendations/<int:rec_id>/dismiss", methods=["POST"])
def dismiss_recommendation(rec_id: int):
    conn = get_db()
    rec = CoverageModel.get_recommendation_by_id(conn, rec_id)
    if not rec:
        abort(404)
    CoverageModel.update_recommendation_status(conn, rec_id, "dismissed")
    flash("Recommendation dismissed.", "info")
    return redirect(url_for("recommendations.list_recommendations", project_id=rec["project_id"]))
