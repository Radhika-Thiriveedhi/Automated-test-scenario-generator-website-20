"""Flask application factory and entrypoint for TestForge."""

from __future__ import annotations

from typing import Type

from flask import Flask, abort, flash, redirect, render_template, request, url_for
from werkzeug.exceptions import RequestEntityTooLarge

from config import Config
from database.db import close_db, get_connection, init_db
from routes import register_blueprints
from services.project_service import seed_demo_if_empty
from utils.file_handler import ensure_directory
from utils.helpers import (
    category_badge_class,
    format_bytes,
    format_timestamp,
    loads_json,
    priority_badge_class,
    risk_badge_class,
    status_badge_class,
)
from utils.security import apply_security_headers, generate_csrf_token, mark_no_store, validate_csrf_token


def create_app(config_class: Type[Config] | Config = Config) -> Flask:
    """Create and configure the TestForge Flask web application."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(config_class)

    for folder_key in (
        "INSTANCE_DIR",
        "UPLOAD_FOLDER",
        "EXTRACTED_FOLDER",
        "GENERATED_TESTS_FOLDER",
        "REPORTS_FOLDER",
    ):
        ensure_directory(app.config[folder_key])

    init_db(app.config["DATABASE_PATH"])

    if app.config.get("SEED_DEMO_DATA", False):
        conn = get_connection(app.config["DATABASE_PATH"])
        try:
            seed_demo_if_empty(
                conn,
                sample_root_dir=app.config["SAMPLE_PROJECTS_DIR"],
                extracted_base_dir=app.config["EXTRACTED_FOLDER"],
                generated_tests_dir=app.config["GENERATED_TESTS_FOLDER"],
            )
        finally:
            conn.close()

    app.teardown_appcontext(close_db)
    register_blueprints(app)

    @app.before_request
    def verify_csrf():
        if request.method in ("POST", "PUT", "PATCH", "DELETE") and app.config.get(
            "WTF_CSRF_ENABLED", True
        ):
            submitted = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
            if not validate_csrf_token(submitted):
                abort(403, description="Invalid or missing CSRF token.")

    @app.after_request
    def add_headers(response):
        response = apply_security_headers(response)
        if request.path.startswith("/api/"):
            mark_no_store(response)
        return response

    @app.context_processor
    def inject_globals():
        return {
            "app_name": app.config.get("APP_NAME", "TestForge"),
            "app_tagline": app.config.get("APP_TAGLINE", ""),
            "app_version": app.config.get("APP_VERSION", "1.0.0"),
            "csrf_token": generate_csrf_token,
        }

    app.jinja_env.filters["format_bytes"] = format_bytes
    app.jinja_env.filters["format_ts"] = format_timestamp
    app.jinja_env.filters["loads_json"] = loads_json
    app.jinja_env.filters["category_badge"] = category_badge_class
    app.jinja_env.filters["status_badge"] = status_badge_class
    app.jinja_env.filters["risk_badge"] = risk_badge_class
    app.jinja_env.filters["priority_badge"] = priority_badge_class

    @app.errorhandler(404)
    def not_found(_err):
        if request.path.startswith("/api/"):
            return {"error": "Resource not found", "status": 404}, 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(err):
        if request.path.startswith("/api/"):
            return {"error": str(getattr(err, "description", "Forbidden")), "status": 403}, 403
        return str(getattr(err, "description", "Forbidden")), 403

    @app.errorhandler(413)
    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_err):
        limit_mb = round(app.config["MAX_CONTENT_LENGTH"] / (1024 * 1024), 1)
        flash(f"Upload rejected: file exceeds {limit_mb} MB size cap.", "danger")
        return redirect(request.referrer or url_for("upload.upload_project"))

    @app.errorhandler(500)
    def internal_error(_err):
        if request.path.startswith("/api/"):
            return {"error": "Internal server error", "status": 500}, 500
        return render_template("errors/500.html"), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5060, debug=False)
