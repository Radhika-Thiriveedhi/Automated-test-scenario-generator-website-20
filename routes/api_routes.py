"""JSON REST API blueprint for TestForge platform automation and diagnostics."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from analyzer.diagnostics import evaluate_project_diagnostics, rollup_portfolio_diagnostics
from coverage.coverage_gap_auditor import build_gap_audit_report
from database.db import get_db
from execution.regression_ranker import rank_project_regression_queue, rollup_portfolio_regression_queue
from generator.mutation_readiness import rollup_portfolio_mutation_readiness, score_project_mutation_readiness
from execution.artifact_verifier import verify_report_file, verify_suite_file
from models.report_model import ReportModel
from models.function_model import FunctionModel
from models.project_model import ProjectModel
from models.coverage_model import CoverageModel
from execution.execution_summary import build_execution_summary
from models.test_case_model import TestCaseModel
from models.test_suite_model import TestSuiteModel
from services.coverage_service import get_project_coverage_details
from services.project_service import load_sample_project
from services.test_case_service import get_test_quality_metrics
from services.test_generation_service import create_custom_test_case
from utils.constants import SCENARIO_STATUSES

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


@api_bp.post("/projects")
def api_create_project():
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name", "")).strip()
    if not name:
        return jsonify({"error": "Project name is required"}), 400
    conn = get_db()
    pid = ProjectModel.create(
        conn,
        name=name[:120],
        description=str(payload.get("description", ""))[:500],
        source_type=str(payload.get("source_type", "api"))[:40],
    )
    return jsonify({"id": pid, "project": ProjectModel.get_by_id(conn, pid)}), 201


@api_bp.get("/projects/<int:project_id>")
def api_project_detail(project_id: int):
    conn = get_db()
    proj = ProjectModel.get_by_id(conn, project_id)
    if not proj:
        return jsonify({"error": "Project not found"}), 404
    functions = FunctionModel.list_by_project(conn, project_id)
    cases = TestCaseModel.list_by_project(conn, project_id)
    return jsonify({"project": proj, "function_count": len(functions), "test_case_count": len(cases)})


@api_bp.delete("/projects/<int:project_id>")
def api_delete_project(project_id: int):
    conn = get_db()
    proj = ProjectModel.get_by_id(conn, project_id)
    if not proj:
        return jsonify({"error": "Project not found"}), 404
    ProjectModel.delete(conn, project_id)
    return jsonify({"deleted": True, "id": project_id})


@api_bp.get("/projects/<int:project_id>/functions")
def api_project_functions(project_id: int):
    conn = get_db()
    if not ProjectModel.get_by_id(conn, project_id):
        return jsonify({"error": "Project not found"}), 404
    return jsonify({"functions": FunctionModel.list_by_project(conn, project_id)})


@api_bp.get("/projects/<int:project_id>/scenarios")
def api_project_scenarios(project_id: int):
    conn = get_db()
    if not ProjectModel.get_by_id(conn, project_id):
        return jsonify({"error": "Project not found"}), 404
    category = request.args.get("category", "").strip() or None
    status = request.args.get("status", "").strip() or None
    cases = TestCaseModel.list_by_project(conn, project_id, category=category, status=status)
    return jsonify({"scenarios": cases, "count": len(cases)})


@api_bp.get("/projects/<int:project_id>/coverage")
def api_project_coverage(project_id: int):
    conn = get_db()
    if not ProjectModel.get_by_id(conn, project_id):
        return jsonify({"error": "Project not found"}), 404
    return jsonify({"coverage": get_project_coverage_details(conn, project_id)})


@api_bp.get("/projects/<int:project_id>/recommendations")
def api_project_recommendations(project_id: int):
    conn = get_db()
    if not ProjectModel.get_by_id(conn, project_id):
        return jsonify({"error": "Project not found"}), 404
    recs = CoverageModel.list_recommendations(conn, project_id)
    return jsonify({"recommendations": recs, "count": len(recs)})


@api_bp.get("/projects/<int:project_id>/executions")
def api_project_executions(project_id: int):
    conn = get_db()
    if not ProjectModel.get_by_id(conn, project_id):
        return jsonify({"error": "Project not found"}), 404
    runs = TestSuiteModel.list_executions(conn, project_id)
    return jsonify({"executions": runs, "summary": build_execution_summary(runs)})


@api_bp.get("/dashboard")
def api_dashboard_summary():
    conn = get_db()
    projects = ProjectModel.list_all(conn)
    executions = TestSuiteModel.list_executions(conn)
    return jsonify({"total_projects": len(projects), "execution_summary": build_execution_summary(executions)})


@api_bp.post("/projects/sample/<string:sample_key>")
def api_load_sample(sample_key: str):
    conn = get_db()
    try:
        pid = load_sample_project(
            conn,
            sample_key,
            sample_root_dir=current_app.config["SAMPLE_PROJECTS_DIR"],
            extracted_base_dir=current_app.config["EXTRACTED_FOLDER"],
            generated_tests_dir=current_app.config["GENERATED_TESTS_FOLDER"],
        )
    except (ValueError, FileNotFoundError) as exc:
        return jsonify({"error": str(exc)}), 404
    return jsonify({"id": pid, "project": ProjectModel.get_by_id(conn, pid)}), 201


@api_bp.get("/projects/<int:project_id>/quality-metrics")
def api_quality_metrics(project_id: int):
    conn = get_db()
    if not ProjectModel.get_by_id(conn, project_id):
        return jsonify({"error": "Project not found"}), 404
    cases = TestCaseModel.list_by_project(conn, project_id)
    return jsonify({"quality": get_test_quality_metrics(cases)})


@api_bp.get("/projects/<int:project_id>/suites")
def api_project_suites(project_id: int):
    conn = get_db()
    if not ProjectModel.get_by_id(conn, project_id):
        return jsonify({"error": "Project not found"}), 404
    suites = TestSuiteModel.list_suites(conn, project_id)
    return jsonify({"suites": suites, "count": len(suites)})


@api_bp.get("/projects/<int:project_id>/history")
def api_project_history(project_id: int):
    conn = get_db()
    if not ProjectModel.get_by_id(conn, project_id):
        return jsonify({"error": "Project not found"}), 404
    history = ProjectModel.list_history(conn, project_id)
    return jsonify({"history": history, "count": len(history)})


@api_bp.patch("/scenarios/<int:scenario_id>/status")
def api_update_scenario_status(scenario_id: int):
    payload = request.get_json(silent=True) or {}
    status = str(payload.get("status", "")).strip().lower()
    if status not in SCENARIO_STATUSES:
        return jsonify({"error": f"Invalid status; expected one of {SCENARIO_STATUSES}"}), 400
    conn = get_db()
    tc = TestCaseModel.get_by_id(conn, scenario_id)
    if not tc:
        return jsonify({"error": "Scenario not found"}), 404
    TestCaseModel.update_status(conn, scenario_id, status)
    return jsonify({"id": scenario_id, "status": status})


@api_bp.post("/functions/<int:function_id>/scenarios")
def api_create_custom_scenario(function_id: int):
    payload = request.get_json(silent=True) or {}
    title = str(payload.get("title", "")).strip() or "API Custom Scenario"
    conn = get_db()
    try:
        tc_id = create_custom_test_case(
            conn,
            function_id=function_id,
            title=title,
            raw_args=str(payload.get("raw_args", "[]")),
            raw_kwargs=str(payload.get("raw_kwargs", "{}")),
            expected_value_raw=str(payload.get("expected_value", "")),
            expected_exception=str(payload.get("expected_exception", "")),
            category=str(payload.get("category", "custom")),
            priority=str(payload.get("priority", "high")),
            rationale=str(payload.get("rationale", "Created via REST API")),
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404
    return jsonify({"id": tc_id, "scenario": TestCaseModel.get_by_id(conn, tc_id)}), 201


def _load_project_diagnostics_tuple(conn, proj: dict) -> dict:
    pid = int(proj["id"])
    fns = FunctionModel.list_by_project(conn, pid)
    cases = TestCaseModel.list_by_project(conn, pid)
    cov = CoverageModel.get_latest_by_project(conn, pid)
    return evaluate_project_diagnostics(proj, fns, cases, cov)


@api_bp.get("/projects/<int:project_id>/diagnostics")
def api_project_diagnostics(project_id: int):
    conn = get_db()
    proj = ProjectModel.get_by_id(conn, project_id)
    if not proj:
        return jsonify({"error": "Project not found"}), 404
    return jsonify({"diagnostics": _load_project_diagnostics_tuple(conn, proj)})


@api_bp.get("/analytics/diagnostics")
def api_portfolio_diagnostics():
    conn = get_db()
    scorecards = [_load_project_diagnostics_tuple(conn, p) for p in ProjectModel.list_all(conn)]
    return jsonify({"portfolio": rollup_portfolio_diagnostics(scorecards)})


def _load_project_gap_audit(conn, proj: dict) -> dict:
    pid = int(proj["id"])
    return build_gap_audit_report(
        proj,
        FunctionModel.list_by_project(conn, pid),
        TestCaseModel.list_by_project(conn, pid),
        TestSuiteModel.list_executions(conn, pid),
    )


@api_bp.get("/projects/<int:project_id>/gap-audit")
def api_project_gap_audit(project_id: int):
    conn = get_db()
    proj = ProjectModel.get_by_id(conn, project_id)
    if not proj:
        return jsonify({"error": "Project not found"}), 404
    return jsonify({"gap_audit": _load_project_gap_audit(conn, proj)})


@api_bp.get("/analytics/gap-audit")
def api_portfolio_gap_audit():
    conn = get_db()
    audits = [_load_project_gap_audit(conn, p) for p in ProjectModel.list_all(conn)]
    return jsonify({"audits": audits, "project_count": len(audits)})


@api_bp.get("/projects/<int:project_id>/verify-artifacts")
def api_verify_project_artifacts(project_id: int):
    conn = get_db()
    if not ProjectModel.get_by_id(conn, project_id):
        return jsonify({"error": "Project not found"}), 404
    suites = [verify_suite_file(s["file_path"]) for s in TestSuiteModel.list_suites(conn, project_id)]
    reports = [verify_report_file(r["file_path"]) for r in ReportModel.list_all(conn, project_id)]
    return jsonify({"suite_checks": suites, "report_checks": reports, "all_suites_valid": all(s["syntax_valid"] for s in suites)})


def _load_mutation_report(conn, proj: dict) -> dict:
    pid = int(proj["id"])
    return score_project_mutation_readiness(proj, FunctionModel.list_by_project(conn, pid), TestCaseModel.list_by_project(conn, pid))


@api_bp.get("/projects/<int:project_id>/mutation-readiness")
def api_project_mutation_readiness(project_id: int):
    conn = get_db()
    proj = ProjectModel.get_by_id(conn, project_id)
    if not proj:
        return jsonify({"error": "Project not found"}), 404
    return jsonify({"mutation_readiness": _load_mutation_report(conn, proj)})


@api_bp.get("/analytics/mutation-readiness")
def api_portfolio_mutation_readiness():
    conn = get_db()
    reports = [_load_mutation_report(conn, p) for p in ProjectModel.list_all(conn)]
    return jsonify({"portfolio": rollup_portfolio_mutation_readiness(reports)})


def _load_regression_queue(conn, proj: dict) -> dict:
    pid = int(proj["id"])
    return rank_project_regression_queue(
        proj,
        FunctionModel.list_by_project(conn, pid),
        TestCaseModel.list_by_project(conn, pid),
        TestSuiteModel.list_executions(conn, pid),
    )


@api_bp.get("/projects/<int:project_id>/regression-priority")
def api_project_regression_priority(project_id: int):
    conn = get_db()
    proj = ProjectModel.get_by_id(conn, project_id)
    if not proj:
        return jsonify({"error": "Project not found"}), 404
    return jsonify({"regression_priority": _load_regression_queue(conn, proj)})


@api_bp.get("/analytics/regression-priority")
def api_portfolio_regression_priority():
    conn = get_db()
    queues = [_load_regression_queue(conn, p) for p in ProjectModel.list_all(conn)]
    return jsonify({"portfolio": rollup_portfolio_regression_queue(queues)})
