"""Project lifecycle management and demo sample seeding service."""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path
from typing import Any

from models.project_model import ProjectModel
from services.code_analysis_service import analyze_and_persist_project
from utils.file_handler import copy_project_tree, ensure_directory, sanitize_filename


SAMPLE_CATALOG = {
    "calculator": {
        "name": "Calculator & Eligibility Engine",
        "description": "Arithmetic operations, check_age conditional branching, discount tiers, factorial loops, and division guards.",
        "version": "v1.0",
    },
    "student_management": {
        "name": "Student Academic Portal",
        "description": "Credit tracking, institutional email checks, attendance thresholds, and weighted grade boundaries.",
        "version": "v1.0",
    },
    "ecommerce": {
        "name": "E-Commerce Checkout Rules",
        "description": "Inventory reservations, free-shipping thresholds, promo code validation, and payment gateway surcharges.",
        "version": "v1.0",
    },
}


def create_project(
    conn: sqlite3.Connection,
    name: str,
    description: str = "",
    source_type: str = "upload_py",
    root_path: str = "",
    version_label: str = "v1.0",
) -> int:
    """Create a new project record."""
    return ProjectModel.create(
        conn,
        name=name,
        description=description,
        source_type=source_type,
        root_path=root_path,
        version_label=version_label,
        status="created",
    )


def load_sample_project(
    conn: sqlite3.Connection,
    sample_key: str,
    sample_root_dir: Path,
    extracted_base_dir: Path,
    generated_tests_dir: Path,
) -> int:
    """Copy a built-in sample project into extracted_projects and run full static analysis."""
    meta = SAMPLE_CATALOG.get(sample_key)
    if not meta:
        raise ValueError(f"Unknown sample project '{sample_key}'.")

    src_dir = Path(sample_root_dir) / sample_key
    if not src_dir.exists():
        raise FileNotFoundError(f"Sample directory missing: {src_dir}")

    project_id = ProjectModel.create(
        conn,
        name=meta["name"],
        description=meta["description"],
        source_type="sample",
        root_path="",
        version_label=meta["version"],
        status="created",
    )

    dest_dir = extracted_base_dir / f"project_{project_id}_{sanitize_filename(sample_key)}"
    copy_project_tree(src_dir, dest_dir)
    ProjectModel.update_status(conn, project_id, "uploaded", root_path=str(dest_dir))

    analyze_and_persist_project(
        conn,
        project_id=project_id,
        generated_tests_dir=generated_tests_dir,
        note="Initial static AST scan of sample codebase",
    )
    return project_id


def delete_project(conn: sqlite3.Connection, project_id: int) -> None:
    """Remove project database records and clean up extracted project folder if safe."""
    project = ProjectModel.get_by_id(conn, project_id)
    if project and project.get("root_path"):
        root = Path(project["root_path"])
        if root.exists() and "extracted_projects" in str(root):
            shutil.rmtree(root, ignore_errors=True)
    ProjectModel.delete(conn, project_id)


def seed_demo_if_empty(
    conn: sqlite3.Connection,
    sample_root_dir: Path,
    extracted_base_dir: Path,
    generated_tests_dir: Path,
) -> None:
    """Populate initial demo projects once on empty database so workbench is ready to inspect."""
    existing = ProjectModel.list_all(conn)
    if existing:
        return

    ensure_directory(extracted_base_dir)
    ensure_directory(generated_tests_dir)
    for key in ("calculator", "student_management", "ecommerce"):
        if (Path(sample_root_dir) / key).exists():
            load_sample_project(
                conn,
                sample_key=key,
                sample_root_dir=sample_root_dir,
                extracted_base_dir=extracted_base_dir,
                generated_tests_dir=generated_tests_dir,
            )
