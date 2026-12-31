"""Function, branch, and missing-test coverage inspection routes."""

from __future__ import annotations

from flask import Blueprint, render_template, request

from database.db import get_db
from models.project_model import ProjectModel
from services.coverage_service import get_project_coverage_details


coverage_bp = Blueprint("coverage", __name__)


def _resolve_project_coverage(conn):
    projects = ProjectModel.list_all(conn)
    project_id = request.args.get("project_id", type=int) or (projects[0]["id"] if projects else None)
    cov = get_project_coverage_details(conn, project_id) if project_id else None
    return projects, project_id, cov


@coverage_bp.route("/coverage")
def coverage_dashboard():
    conn = get_db()
    projects, project_id, cov = _resolve_project_coverage(conn)
    return render_template(
        "coverage/coverage_dashboard.html",
        projects=projects,
        selected_project_id=project_id,
        coverage=cov,
    )


@coverage_bp.route("/coverage/functions")
def function_coverage():
    conn = get_db()
    projects, project_id, cov = _resolve_project_coverage(conn)
    per_function = cov.get("details", {}).get("per_function", []) if cov else []
    return render_template(
        "coverage/function_coverage.html",
        projects=projects,
        selected_project_id=project_id,
        coverage=cov,
        per_function=per_function,
    )


@coverage_bp.route("/coverage/branches")
def branch_coverage():
    conn = get_db()
    projects, project_id, cov = _resolve_project_coverage(conn)
    branch_details = cov.get("details", {}).get("branch_details", []) if cov else []
    return render_template(
        "coverage/branch_coverage.html",
        projects=projects,
        selected_project_id=project_id,
        coverage=cov,
        branch_details=branch_details,
    )


@coverage_bp.route("/coverage/missing")
def missing_tests():
    conn = get_db()
    projects, project_id, cov = _resolve_project_coverage(conn)
    gaps = cov.get("details", {}).get("missing_gaps", []) if cov else []
    return render_template(
        "coverage/missing_tests.html",
        projects=projects,
        selected_project_id=project_id,
        coverage=cov,
        gaps=gaps,
    )
