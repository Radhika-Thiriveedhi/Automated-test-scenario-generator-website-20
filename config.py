"""Central configuration for the TestForge application."""

from __future__ import annotations

import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Default configuration for TestForge web application and analysis engines."""

    APP_NAME = "TestForge"
    APP_VERSION = "1.0.0"
    APP_TAGLINE = "Static AST Analysis & Automated Pytest Scenario Workbench"
    SECRET_KEY = os.environ.get("TESTFORGE_SECRET_KEY", "testforge-local-workbench-key-2026")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    WTF_CSRF_ENABLED = True

    BASE_DIR = BASE_DIR
    INSTANCE_DIR = BASE_DIR / "instance"
    DATABASE_PATH = Path(os.environ.get("TESTFORGE_DB_PATH", str(INSTANCE_DIR / "testforge.db")))

    UPLOAD_FOLDER = BASE_DIR / "uploads"
    EXTRACTED_FOLDER = BASE_DIR / "extracted_projects"
    GENERATED_TESTS_FOLDER = BASE_DIR / "generated_tests"
    REPORTS_FOLDER = BASE_DIR / "generated_reports"
    SAMPLE_PROJECTS_DIR = BASE_DIR / "sample_projects"

    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB upload ceiling
    MAX_EXTRACTED_SIZE_BYTES = 32 * 1024 * 1024  # 32 MB ZIP decompression ceiling
    MAX_EXTRACTED_FILES = 300
    MAX_SINGLE_SOURCE_BYTES = 1 * 1024 * 1024  # 1 MB per Python source file
    ALLOWED_EXTENSIONS = {".py", ".zip"}

    EXECUTION_TIMEOUT_SECONDS = 15

    @classmethod
    def has_custom_secret(cls) -> bool:
        """Return True when TESTFORGE_SECRET_KEY is overridden outside development defaults."""
        return bool(os.environ.get("TESTFORGE_SECRET_KEY", "").strip())
    SEED_DEMO_DATA = True


class TestingConfig(Config):
    """Configuration profile used by automated tests."""

    TESTING = True
    WTF_CSRF_ENABLED = False
    SEED_DEMO_DATA = False
    SESSION_COOKIE_HTTPONLY = True
