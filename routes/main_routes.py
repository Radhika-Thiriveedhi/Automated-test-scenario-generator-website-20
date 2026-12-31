"""Landing workbench and instant AST quick-analyzer routes."""

from __future__ import annotations

import ast
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from analyzer.code_analysis_engine import CodeAnalysisEngine
from analyzer.complexity_analyzer import analyze_module_complexity
from analyzer.function_analyzer import analyze_function
from database.db import get_db
from generator.test_scenario_generator import TestScenarioGenerator
from models.function_model import FunctionModel
from models.project_model import ProjectModel
from models.test_case_model import TestCaseModel
from models.test_suite_model import TestSuiteModel
from scanner.function_extractor import extract_functions
from services.coverage_service import get_project_coverage_details
from services.project_service import SAMPLE_CATALOG, create_project
from services.code_analysis_service import analyze_and_persist_project
from services.upload_service import ingest_code_snippet


main_bp = Blueprint("main", __name__)

DEFAULT_DEMO_SNIPPET = '''def check_age(age: int) -> str:
    if age < 0:
        return "Invalid age"
    elif age >= 18:
        return "Eligible"
    else:
        return "Not eligible"
'''


@main_bp.route("/", methods=["GET", "POST"])
def index():
    conn = get_db()
    projects = ProjectModel.list_all(conn)
    functions = FunctionModel.list_by_project(conn)
    test_cases = TestCaseModel.list_by_project(conn)
    executions = TestSuiteModel.list_executions(conn)

    quick_result = None
    snippet_text = DEFAULT_DEMO_SNIPPET

    if request.method == "POST":
        action = request.form.get("action", "preview")
        snippet_text = request.form.get("source_code", "").strip() or DEFAULT_DEMO_SNIPPET
        if action == "save_project":
            pname = request.form.get("project_name", "").strip() or "Quick Snippet Lab"
            pid = create_project(
                conn,
                name=pname,
                description="Created from Quick AST Sandbox on landing workbench.",
                source_type="snippet",
            )
            ok, msg = ingest_code_snippet(
                conn,
                project_id=pid,
                filename="snippet.py",
                source_code=snippet_text,
                extracted_dir=current_app.config["EXTRACTED_FOLDER"],
            )
            if ok:
                analyze_and_persist_project(
                    conn,
                    project_id=pid,
                    generated_tests_dir=current_app.config["GENERATED_TESTS_FOLDER"],
                    note="Created and analyzed from quick workbench",
                )
                flash("Snippet saved as a project and analyzed cleanly.", "success")
                return redirect(url_for("projects.project_details", project_id=pid))
            flash(msg, "danger")
        else:
            try:
                tree = ast.parse(snippet_text)
                mod_comp = analyze_module_complexity(snippet_text)
                extracted = extract_functions(tree, snippet_text)
                gen = TestScenarioGenerator()
                analyzed_list = []
                for fn in extracted:
                    afn = analyze_function(fn, mod_comp)
                    scenarios = gen.generate_for_function(afn)
                    analyzed_list.append({"function": afn, "scenarios": scenarios})
                quick_result = {"entries": analyzed_list, "error": ""}
            except SyntaxError as exc:
                quick_result = {"entries": [], "error": f"SyntaxError at line {exc.lineno}: {exc.msg}"}

    avg_cov = 0.0
    if projects:
        scores = [float(p["latest_coverage"] or 0.0) for p in projects]
        avg_cov = round(sum(scores) / len(scores), 1)

    return render_template(
        "index.html",
        projects=projects,
        sample_catalog=SAMPLE_CATALOG,
        stats={
            "projects": len(projects),
            "functions": len(functions),
            "scenarios": len(test_cases),
            "executions": len(executions),
            "avg_coverage": avg_cov,
        },
        snippet_text=snippet_text,
        quick_result=quick_result,
    )
