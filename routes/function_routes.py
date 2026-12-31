"""Extracted functions, classes, parameters, and function AST detail routes."""

from __future__ import annotations

from flask import Blueprint, abort, render_template, request

from database.db import get_db
from models.project_model import ProjectModel
from services.function_service import get_function_detail_bundle, list_analysis_overview
from utils.helpers import loads_json


function_bp = Blueprint("functions", __name__)


@function_bp.route("/functions")
def list_functions():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    projects = ProjectModel.list_all(conn)
    overview = list_analysis_overview(conn, project_id)
    return render_template(
        "analysis/functions.html",
        projects=projects,
        selected_project_id=project_id,
        functions=overview["functions"],
    )


@function_bp.route("/functions/<int:function_id>")
def function_details(function_id: int):
    conn = get_db()
    bundle = get_function_detail_bundle(conn, function_id)
    if not bundle:
        abort(404)
    return render_template(
        "analysis/function_details.html",
        fn=bundle["function"],
        parameters=bundle["parameters"],
        test_cases=bundle["test_cases"],
    )


@function_bp.route("/classes")
def list_classes():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    projects = ProjectModel.list_all(conn)
    overview = list_analysis_overview(conn, project_id)
    for cls in overview["classes"]:
        cls["base_classes"] = loads_json(cls.get("base_classes_json"), [])
    return render_template(
        "analysis/classes.html",
        projects=projects,
        selected_project_id=project_id,
        classes=overview["classes"],
    )


@function_bp.route("/parameters")
def list_parameters():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    projects = ProjectModel.list_all(conn)
    overview = list_analysis_overview(conn, project_id)
    for pr in overview["parameters"]:
        pr["constraints"] = loads_json(pr.get("constraints_json"), [])
    return render_template(
        "analysis/parameters.html",
        projects=projects,
        selected_project_id=project_id,
        parameters=overview["parameters"],
    )
