"""Project portfolio management routes."""

from __future__ import annotations

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from database.db import get_db
from models.class_model import ClassModel
from models.file_model import FileModel
from models.function_model import FunctionModel
from models.project_model import ProjectModel
from models.test_case_model import TestCaseModel
from models.test_suite_model import TestSuiteModel
from services.coverage_service import get_project_coverage_details
from services.project_service import SAMPLE_CATALOG, create_project, delete_project, load_sample_project
from utils.helpers import loads_json
from utils.validators import validate_project_name


project_bp = Blueprint("projects", __name__)


@project_bp.route("/projects")
def list_projects():
    conn = get_db()
    projects = ProjectModel.list_all(conn)
    return render_template("projects/projects.html", projects=projects, sample_catalog=SAMPLE_CATALOG)


@project_bp.route("/projects/create", methods=["GET", "POST"])
def create_project_view():
    if request.method == "POST":
        conn = get_db()
        ok, name_or_err = validate_project_name(request.form.get("name", ""))
        if not ok:
            flash(name_or_err, "danger")
            return render_template("projects/create_project.html")

        description = request.form.get("description", "").strip()
        version_label = request.form.get("version_label", "v1.0").strip() or "v1.0"
        source_type = request.form.get("source_type", "upload_py")

        pid = create_project(
            conn,
            name=name_or_err,
            description=description,
            source_type=source_type,
            version_label=version_label,
        )
        flash(f"Project '{name_or_err}' created. Upload Python files or a ZIP archive next.", "success")
        return redirect(url_for("upload.upload_project", project_id=pid))

    return render_template("projects/create_project.html")


@project_bp.route("/projects/<int:project_id>")
def project_details(project_id: int):
    conn = get_db()
    project = ProjectModel.get_by_id(conn, project_id)
    if not project:
        abort(404)

    files = FileModel.list_by_project(conn, project_id)
    classes = ClassModel.list_by_project(conn, project_id)
    functions = FunctionModel.list_by_project(conn, project_id)
    test_cases = TestCaseModel.list_by_project(conn, project_id)
    suites = TestSuiteModel.list_suites(conn, project_id)
    executions = TestSuiteModel.list_executions(conn, project_id)
    coverage = get_project_coverage_details(conn, project_id)

    return render_template(
        "projects/project_details.html",
        project=project,
        files=files,
        classes=classes,
        functions=functions,
        test_cases=test_cases,
        suites=suites,
        executions=executions,
        coverage=coverage,
    )


@project_bp.route("/projects/<int:project_id>/files")
def project_files(project_id: int):
    conn = get_db()
    project = ProjectModel.get_by_id(conn, project_id)
    if not project:
        abort(404)
    files = FileModel.list_by_project(conn, project_id)
    for f in files:
        f["imports"] = loads_json(f.get("imports_json"), [])
    return render_template("projects/project_files.html", project=project, files=files)


@project_bp.route("/projects/load-sample/<sample_key>", methods=["POST"])
def load_sample(sample_key: str):
    conn = get_db()
    try:
        pid = load_sample_project(
            conn,
            sample_key=sample_key,
            sample_root_dir=current_app.config["SAMPLE_PROJECTS_DIR"],
            extracted_base_dir=current_app.config["EXTRACTED_FOLDER"],
            generated_tests_dir=current_app.config["GENERATED_TESTS_FOLDER"],
        )
        flash(f"Sample project loaded and analyzed via AST.", "success")
        return redirect(url_for("projects.project_details", project_id=pid))
    except Exception as exc:
        flash(f"Could not load sample project: {exc}", "danger")
        return redirect(url_for("projects.list_projects"))


@project_bp.route("/projects/<int:project_id>/delete", methods=["POST"])
def delete_project_route(project_id: int):
    conn = get_db()
    project = ProjectModel.get_by_id(conn, project_id)
    if not project:
        abort(404)
    delete_project(conn, project_id)
    flash(f"Deleted project '{project['name']}'.", "warning")
    return redirect(url_for("projects.list_projects"))
