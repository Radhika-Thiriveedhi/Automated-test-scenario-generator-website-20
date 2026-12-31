"""Analysis history timeline and two-version snapshot comparison routes."""

from __future__ import annotations

from flask import Blueprint, render_template, request

from database.db import get_db
from models.project_model import ProjectModel
from services.function_service import compare_history_snapshots


history_bp = Blueprint("history", __name__)


@history_bp.route("/history")
@history_bp.route("/history/compare")
def analysis_history():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    left_id = request.args.get("left_id", type=int)
    right_id = request.args.get("right_id", type=int)

    projects = ProjectModel.list_all(conn)
    snapshots = ProjectModel.list_history(conn, project_id)

    comparison = None
    if left_id and right_id:
        comparison = compare_history_snapshots(conn, left_id, right_id)
    elif len(snapshots) >= 2:
        comparison = compare_history_snapshots(conn, snapshots[1]["id"], snapshots[0]["id"])

    return render_template(
        "history/analysis_history.html",
        projects=projects,
        selected_project_id=project_id,
        snapshots=snapshots,
        comparison=comparison,
        left_id=left_id,
        right_id=right_id,
    )
