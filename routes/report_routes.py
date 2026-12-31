"""PDF report generation, HTML preview, and CSV export routes."""

from __future__ import annotations

from pathlib import Path
from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)

from database.db import get_db
from models.function_model import FunctionModel
from models.project_model import ProjectModel
from models.report_model import ReportModel
from models.test_case_model import TestCaseModel
from models.test_suite_model import TestSuiteModel
from services.coverage_service import get_project_coverage_details
from services.report_service import export_scenarios_csv, generate_pdf_report


report_bp = Blueprint("reports", __name__)


@report_bp.route("/reports")
def list_reports():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    projects = ProjectModel.list_all(conn)
    reports = ReportModel.list_all(conn, project_id)
    return render_template(
        "reports/reports.html",
        projects=projects,
        selected_project_id=project_id,
        reports=reports,
    )


@report_bp.route("/reports/preview/<int:project_id>")
def report_preview(project_id: int):
    conn = get_db()
    project = ProjectModel.get_by_id(conn, project_id)
    if not project:
        abort(404)
    functions = [f for f in FunctionModel.list_by_project(conn, project_id) if f.get("name") != "__init__"]
    cases = TestCaseModel.list_by_project(conn, project_id)
    coverage = get_project_coverage_details(conn, project_id)
    executions = TestSuiteModel.list_executions(conn, project_id)
    return render_template(
        "reports/report_preview.html",
        project=project,
        functions=functions,
        test_cases=cases,
        coverage=coverage,
        executions=executions,
    )


@report_bp.route("/reports/generate/<int:project_id>", methods=["POST"])
def generate_report(project_id: int):
    conn = get_db()
    report_type = request.form.get("report_type", "executive_pdf")
    if report_type == "csv_matrix":
        csv_text = export_scenarios_csv(conn, project_id)
        return Response(
            csv_text,
            mimetype="text/csv",
            headers={"Content-Disposition": f'attachment; filename="testforge_scenarios_{project_id}.csv"'},
        )

    result = generate_pdf_report(
        conn,
        project_id=project_id,
        reports_dir=current_app.config["REPORTS_FOLDER"],
        report_type=report_type,
    )
    flash(f"Generated PDF report: {result['title']}.", "success")
    return redirect(url_for("reports.download_report", report_id=result["id"]))


@report_bp.route("/reports/download/<int:report_id>")
def download_report(report_id: int):
    conn = get_db()
    report = ReportModel.get_by_id(conn, report_id)
    if not report:
        abort(404)
    fpath = Path(report["file_path"])
    if not fpath.exists():
        flash("Report artifact missing on disk.", "danger")
        return redirect(url_for("reports.list_reports"))
    return send_file(str(fpath), as_attachment=True, download_name=fpath.name)
