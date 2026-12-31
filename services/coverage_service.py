"""Coverage calculation and recommendation refresh service."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from coverage.coverage_analyzer import CoverageAnalyzer
from models.coverage_model import CoverageModel
from models.function_model import FunctionModel
from models.test_case_model import TestCaseModel
from recommendations.recommendation_engine import RecommendationEngine


def recalculate_coverage_and_recommendations(
    conn: sqlite3.Connection,
    project_id: int,
    dynamic_coverage: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Recompute static + dynamic coverage and refresh prioritized recommendations."""
    functions = FunctionModel.list_by_project(conn, project_id)
    test_cases = TestCaseModel.list_by_project(conn, project_id)

    cov_analyzer = CoverageAnalyzer()
    cov_payload = cov_analyzer.analyze(functions, test_cases, dynamic_coverage=dynamic_coverage)
    CoverageModel.save_coverage(conn, {"project_id": project_id, **cov_payload})

    rec_engine = RecommendationEngine()
    recs = rec_engine.generate(functions, test_cases, cov_payload)
    CoverageModel.replace_recommendations(conn, project_id, recs)
    return cov_payload


def get_project_coverage_details(
    conn: sqlite3.Connection, project_id: int
) -> dict[str, Any]:
    """Return latest stored coverage row with parsed details JSON."""
    row = CoverageModel.get_latest_by_project(conn, project_id)
    if not row:
        return recalculate_coverage_and_recommendations(conn, project_id)
    try:
        details = json.loads(row.get("details_json") or "{}")
    except Exception:
        details = {}
    return {**row, "details": details}
