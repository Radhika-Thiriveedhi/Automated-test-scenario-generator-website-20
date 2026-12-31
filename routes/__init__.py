"""Blueprint registration for TestForge routes."""

from __future__ import annotations

from flask import Flask

from routes.analysis_routes import analysis_bp
from routes.api_routes import api_bp
from routes.coverage_routes import coverage_bp
from routes.dashboard_routes import dashboard_bp
from routes.execution_routes import execution_bp
from routes.function_routes import function_bp
from routes.generation_routes import generation_bp
from routes.history_routes import history_bp
from routes.main_routes import main_bp
from routes.project_routes import project_bp
from routes.recommendation_routes import recommendation_bp
from routes.report_routes import report_bp
from routes.scan_routes import scan_bp
from routes.test_case_routes import test_case_bp
from routes.upload_routes import upload_bp


def register_blueprints(app: Flask) -> None:
    """Register all 14 modular feature blueprints on the Flask app."""
    for bp in (
        main_bp,
        dashboard_bp,
        project_bp,
        upload_bp,
        scan_bp,
        function_bp,
        analysis_bp,
        generation_bp,
        test_case_bp,
        execution_bp,
        coverage_bp,
        recommendation_bp,
        history_bp,
        report_bp,
        api_bp,
    ):
        app.register_blueprint(bp)
