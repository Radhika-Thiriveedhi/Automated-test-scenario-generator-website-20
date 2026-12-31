"""Engineering analytics dashboard and Chart.js data feed routes."""

from __future__ import annotations

from collections import Counter
from flask import Blueprint, jsonify, render_template, request

from database.db import get_db
from models.coverage_model import CoverageModel
from models.function_model import FunctionModel
from models.project_model import ProjectModel
from models.test_case_model import TestCaseModel
from models.test_suite_model import TestSuiteModel
from services.test_case_service import get_test_quality_metrics
from services.test_execution_service import get_execution_overview


dashboard_bp = Blueprint("dashboard", __name__)


def _build_chart_payload(conn, project_id: int | None = None) -> dict:
    cases = TestCaseModel.list_by_project(conn, project_id)
    functions = FunctionModel.list_by_project(conn, project_id)
    executions = TestSuiteModel.list_executions(conn, project_id)
    cov_rows = CoverageModel.list_latest_all(conn)

    cat_counts = Counter(tc.get("category", "positive") for tc in cases if not tc.get("is_duplicate"))
    risk_counts = Counter(fn.get("risk_level", "Low") for fn in functions if fn.get("name") != "__init__")

    passed_total = sum(int(e.get("passed_tests", 0)) for e in executions)
    failed_total = sum(int(e.get("failed_tests", 0)) + int(e.get("error_tests", 0)) for e in executions)

    return {
        "categories": {
            "labels": ["Positive", "Boundary", "Exception", "Negative", "Branch", "Edge", "Custom"],
            "values": [
                cat_counts.get("positive", 0),
                cat_counts.get("boundary", 0),
                cat_counts.get("exception", 0),
                cat_counts.get("negative", 0),
                cat_counts.get("branch", 0),
                cat_counts.get("edge", 0),
                cat_counts.get("custom", 0),
            ],
        },
        "complexity_risk": {
            "labels": ["Low", "Moderate", "High", "Critical"],
            "values": [
                risk_counts.get("Low", 0),
                risk_counts.get("Moderate", 0),
                risk_counts.get("High", 0),
                risk_counts.get("Critical", 0),
            ],
        },
        "coverage_by_project": {
            "labels": [r["project_name"][:22] for r in cov_rows],
            "function_cov": [r["function_coverage_pct"] for r in cov_rows],
            "branch_cov": [r["branch_coverage_pct"] for r in cov_rows],
            "overall": [r["overall_score"] for r in cov_rows],
        },
        "execution_split": {
            "passed": passed_total,
            "failed": failed_total,
        },
    }


@dashboard_bp.route("/dashboard")
def dashboard():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    projects = ProjectModel.list_all(conn)
    functions = [f for f in FunctionModel.list_by_project(conn, project_id) if f.get("name") != "__init__"]
    cases = TestCaseModel.list_by_project(conn, project_id)
    exec_overview = get_execution_overview(conn, project_id)
    quality = get_test_quality_metrics(cases)
    cov_rows = CoverageModel.list_latest_all(conn)
    recs = CoverageModel.list_recommendations(conn, project_id)

    avg_cov = round(sum(float(r["overall_score"]) for r in cov_rows) / len(cov_rows), 1) if cov_rows else 0.0
    chart_payload = _build_chart_payload(conn, project_id)

    return render_template(
        "dashboard.html",
        projects=projects,
        selected_project_id=project_id,
        metrics={
            "total_projects": len(projects),
            "total_functions": len(functions),
            "total_scenarios": len(cases),
            "passed_tests": exec_overview["summary"]["total_passed"],
            "failed_tests": exec_overview["summary"]["total_failed"],
            "pass_rate": exec_overview["summary"]["pass_rate_pct"],
            "avg_coverage": avg_cov,
            "avg_quality": quality["avg_quality"],
            "open_recommendations": sum(1 for r in recs if r.get("status") == "open"),
        },
        top_functions=sorted(functions, key=lambda f: f.get("cyclomatic_complexity", 1), reverse=True)[:8],
        recent_executions=exec_overview["executions"][:6],
        recommendations=recs[:6],
        chart_payload=chart_payload,
    )


@dashboard_bp.route("/api/dashboard/charts")
def dashboard_charts_api():
    conn = get_db()
    project_id = request.args.get("project_id", type=int)
    return jsonify(_build_chart_payload(conn, project_id))
