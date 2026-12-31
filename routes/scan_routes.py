"""Source scanning trigger and JSON status routes."""

from __future__ import annotations

from flask import Blueprint, abort, current_app, flash, jsonify, redirect, request, url_for

from database.db import get_db
from models.file_model import FileModel
from models.project_model import ProjectModel
from services.code_analysis_service import analyze_and_persist_project


scan_bp = Blueprint("scan", __name__)


@scan_bp.route("/scan/<int:project_id>/run", methods=["POST"])
def run_scan(project_id: int):
    conn = get_db()
    project = ProjectModel.get_by_id(conn, project_id)
    if not project:
        abort(404)

    version_tag = request.form.get("version_tag", "").strip() or project.get("version_label", "v1.0")
    note = request.form.get("note", "Re-scan triggered from project workspace").strip()
    try:
        summary = analyze_and_persist_project(
            conn,
            project_id=project_id,
            generated_tests_dir=current_app.config["GENERATED_TESTS_FOLDER"],
            version_tag=version_tag,
            note=note,
        )
        flash(
            f"Scanned {summary['analysis_summary']['total_files']} file(s) and generated "
            f"{summary['generation_summary']['total']} test scenarios.",
            "success",
        )
    except Exception as exc:
        flash(f"Scan failed: {exc}", "danger")

    return redirect(url_for("projects.project_details", project_id=project_id))


@scan_bp.route("/scan/<int:project_id>/status")
def scan_status(project_id: int):
    conn = get_db()
    project = ProjectModel.get_by_id(conn, project_id)
    if not project:
        return jsonify({"error": "Project not found"}), 404
    files = FileModel.list_by_project(conn, project_id)
    return jsonify(
        {
            "project_id": project_id,
            "status": project["status"],
            "file_count": len(files),
            "version_label": project["version_label"],
        }
    )
