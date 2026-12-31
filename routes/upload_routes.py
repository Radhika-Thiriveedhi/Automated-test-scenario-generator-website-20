"""Python file, ZIP archive, and inline code upload routes."""

from __future__ import annotations

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for

from database.db import get_db
from models.project_model import ProjectModel
from services.code_analysis_service import analyze_and_persist_project
from services.project_service import create_project
from services.upload_service import ingest_code_snippet, ingest_uploaded_file
from utils.validators import validate_project_name


upload_bp = Blueprint("upload", __name__)


@upload_bp.route("/upload", methods=["GET", "POST"])
@upload_bp.route("/upload/<int:project_id>", methods=["GET", "POST"])
def upload_project(project_id: int | None = None):
    conn = get_db()
    projects = ProjectModel.list_all(conn)
    selected_project = ProjectModel.get_by_id(conn, project_id) if project_id else None

    if request.method == "POST":
        target_pid = request.form.get("project_id", type=int) or project_id
        if not target_pid:
            ok, pname = validate_project_name(request.form.get("project_name", "") or "Uploaded Python Suite")
            if not ok:
                flash(pname, "danger")
                return render_template("upload/upload_project.html", projects=projects, selected_project=selected_project)
            target_pid = create_project(
                conn,
                name=pname,
                description=request.form.get("description", "").strip(),
                source_type="upload_zip" if request.form.get("upload_mode") == "file" else "snippet",
                version_label=request.form.get("version_label", "v1.0").strip() or "v1.0",
            )
        else:
            existing = ProjectModel.get_by_id(conn, target_pid)
            if not existing:
                abort(404)

        mode = request.form.get("upload_mode", "file")
        if mode == "snippet":
            filename = request.form.get("snippet_filename", "module.py").strip() or "module.py"
            source_code = request.form.get("source_code", "")
            ok, msg = ingest_code_snippet(
                conn,
                project_id=target_pid,
                filename=filename,
                source_code=source_code,
                extracted_dir=current_app.config["EXTRACTED_FOLDER"],
            )
        else:
            uploaded = request.files.get("source_file")
            if not uploaded or not uploaded.filename:
                flash("Please choose a .py file or .zip archive to upload.", "danger")
                return render_template("upload/upload_project.html", projects=projects, selected_project=selected_project)
            ok, msg = ingest_uploaded_file(
                conn,
                project_id=target_pid,
                file_storage=uploaded,
                upload_dir=current_app.config["UPLOAD_FOLDER"],
                extracted_dir=current_app.config["EXTRACTED_FOLDER"],
                allowed_extensions=current_app.config["ALLOWED_EXTENSIONS"],
                max_extracted_bytes=current_app.config["MAX_EXTRACTED_SIZE_BYTES"],
                max_extracted_files=current_app.config["MAX_EXTRACTED_FILES"],
            )

        if not ok:
            flash(msg, "danger")
            return render_template("upload/upload_project.html", projects=projects, selected_project=selected_project)

        flash(msg, "success")
        if request.form.get("auto_analyze", "1") == "1":
            return redirect(url_for("upload.scan_progress", project_id=target_pid, run="1"))
        return redirect(url_for("projects.project_details", project_id=target_pid))

    return render_template("upload/upload_project.html", projects=projects, selected_project=selected_project)


@upload_bp.route("/scan-progress/<int:project_id>")
def scan_progress(project_id: int):
    conn = get_db()
    project = ProjectModel.get_by_id(conn, project_id)
    if not project:
        abort(404)

    auto_run = request.args.get("run") == "1"
    if auto_run:
        version_tag = request.args.get("version") or project.get("version_label") or "v1.0"
        summary = analyze_and_persist_project(
            conn,
            project_id=project_id,
            generated_tests_dir=current_app.config["GENERATED_TESTS_FOLDER"],
            version_tag=version_tag,
            note="Automated static AST scan & Pytest generation",
        )
        flash("Source scan, AST analysis, and test scenario generation completed.", "success")
        return render_template(
            "upload/scan_progress.html",
            project=ProjectModel.get_by_id(conn, project_id),
            summary=summary,
            completed=True,
        )

    return render_template("upload/scan_progress.html", project=project, summary=None, completed=False)
