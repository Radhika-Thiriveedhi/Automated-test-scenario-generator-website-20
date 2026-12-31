"""JSON REST API blueprint for TestForge platform automation and diagnostics."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify

from database.db import get_db
from models.project_model import ProjectModel

api_bp = Blueprint("api", __name__, url_prefix="/api")


@api_bp.get("/health")
def api_health():
    conn = get_db()
    projects = ProjectModel.list_all(conn)
    return jsonify(
        {
            "status": "ok",
            "app": current_app.config.get("APP_NAME", "TestForge"),
            "version": current_app.config.get("APP_VERSION", "1.0.0"),
            "project_count": len(projects),
        }
    )


@api_bp.get("/projects")
def api_list_projects():
    conn = get_db()
    return jsonify({"projects": ProjectModel.list_all(conn)})
