"""Orchestrates scanning, AST analysis, scenario synthesis, coverage, recommendations, and history."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from analyzer.code_analysis_engine import CodeAnalysisEngine
from models.class_model import ClassModel
from models.file_model import FileModel
from models.function_model import FunctionModel
from models.parameter_model import ParameterModel
from models.project_model import ProjectModel
from scanner.scan_engine import ScanEngine
from services.coverage_service import recalculate_coverage_and_recommendations
from services.test_generation_service import generate_and_save_project_tests


def analyze_and_persist_project(
    conn: sqlite3.Connection,
    project_id: int,
    generated_tests_dir: Path,
    version_tag: str | None = None,
    note: str = "AST scan & scenario generation",
) -> dict[str, Any]:
    """Scan a project's source files, analyze AST/Radon metrics, generate tests, and update coverage."""
    project = ProjectModel.get_by_id(conn, project_id)
    if not project:
        raise ValueError(f"Project {project_id} not found.")

    root_path = Path(project["root_path"])
    if not root_path.exists():
        raise FileNotFoundError(f"Project source folder not found: {root_path}")

    scanner = ScanEngine()
    scan_result = scanner.scan(root_path)

    analyzer = CodeAnalysisEngine()
    analysis = analyzer.analyze_scan(scan_result)

    # Clear prior scan data cleanly while preserving historical snapshots & execution history
    ProjectModel.clear_analysis_artifacts(conn, project_id)

    total_classes = 0
    total_functions = 0
    total_branches = 0
    persisted_functions: list[dict[str, Any]] = []

    for fmeta in analysis["files"]:
        file_id = FileModel.create(
            conn,
            project_id=project_id,
            relative_path=fmeta["relative_path"],
            file_name=fmeta["file_name"],
            size_bytes=int(fmeta["size_bytes"]),
            line_count=int(fmeta["line_count"]),
            sha256_hash=fmeta["sha256_hash"],
            imports=fmeta.get("imports", []),
            syntax_valid=bool(fmeta.get("syntax_valid", True)),
            syntax_error=fmeta.get("syntax_error", ""),
            is_test_file=bool(fmeta.get("is_test_file", False)),
        )

        class_id_by_name: dict[str, int] = {}
        for cls_rec in fmeta.get("classes", []):
            cid = ClassModel.create(
                conn,
                project_id=project_id,
                file_id=file_id,
                name=cls_rec["name"],
                base_classes=cls_rec.get("base_classes", []),
                decorators=cls_rec.get("decorators", []),
                docstring=cls_rec.get("docstring", ""),
                line_start=cls_rec.get("line_start", 1),
                line_end=cls_rec.get("line_end", 1),
                method_count=cls_rec.get("method_count", 0),
            )
            class_id_by_name[cls_rec["name"]] = cid
            total_classes += 1

        for fn_rec in fmeta.get("functions", []):
            cid = class_id_by_name.get(fn_rec.get("class_name") or "")
            fn_payload = {
                **fn_rec,
                "project_id": project_id,
                "file_id": file_id,
                "class_id": cid,
            }
            fn_id = FunctionModel.create(conn, fn_payload)
            ParameterModel.create_many(conn, fn_id, fn_rec.get("parameters", []))
            total_functions += 1
            total_branches += int(fn_rec.get("branch_count", 1))
            persisted_functions.append({**fn_payload, "id": fn_id})

    # Generate initial test scenarios & Pytest suite
    gen_summary = generate_and_save_project_tests(
        conn,
        project_id=project_id,
        project_name=project["name"],
        analyzed_functions=persisted_functions,
        generated_tests_dir=generated_tests_dir,
    )

    # Calculate coverage & recommendations
    cov_summary = recalculate_coverage_and_recommendations(conn, project_id)

    new_version = version_tag or project.get("version_label") or "v1.0"
    ProjectModel.update_status(conn, project_id, "analyzed", version_label=new_version)

    # Record history snapshot for version comparison
    snapshot = {
        "functions": [
            {
                "qualified_name": f["qualified_name"],
                "relative_path": f["relative_path"],
                "complexity": f["cyclomatic_complexity"],
                "branch_count": f["branch_count"],
                "conditions": f["condition_count"],
            }
            for f in persisted_functions
        ],
        "scenarios_count": gen_summary["metrics"]["total"],
        "by_category": gen_summary["metrics"]["by_category"],
    }
    ProjectModel.add_history_snapshot(
        conn,
        project_id=project_id,
        version_tag=new_version,
        files_scanned=analysis["summary"]["total_files"],
        functions_found=total_functions,
        classes_found=total_classes,
        branches_found=total_branches,
        scenarios_generated=gen_summary["metrics"]["total"],
        avg_complexity=analysis["summary"]["avg_complexity"],
        coverage_pct=cov_summary["overall_score"],
        snapshot=snapshot,
        summary_note=note,
    )

    return {
        "analysis_summary": analysis["summary"],
        "generation_summary": gen_summary["metrics"],
        "coverage_summary": cov_summary,
    }
