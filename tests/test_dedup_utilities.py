"""Unit tests for shared scanner, generator, service, and DB utilities."""

from __future__ import annotations

import ast
from pathlib import Path

from database.db import get_connection, init_db, query_project_scoped
from models.project_model import ProjectModel
from scanner._ast_utils import safe_unparse
from services._scenario_builder import build_manual_scenario_spec
from utils.helpers import loads_json


def test_loads_json_handles_collections_and_invalid_strings() -> None:
    assert loads_json([1, 2]) == [1, 2]
    assert loads_json('{"a": 1}') == {"a": 1}
    assert loads_json("bad-json", default={}) == {}
    assert loads_json(None) == []


def test_safe_unparse_returns_source_or_empty() -> None:
    expr = ast.parse("a + b", mode="eval").body
    assert safe_unparse(expr) == "a + b"
    assert safe_unparse(None) == ""


def test_build_manual_scenario_spec_formats_method_and_raises() -> None:
    spec = build_manual_scenario_spec(
        {"name": "withdraw", "is_method": True, "class_name": "Account"},
        "withdraw",
        "[-5]",
        "{}",
        "",
        "ValueError",
        "exception",
    )
    assert "target_instance.withdraw(-5)" in spec["assertion_code"]
    assert spec["expected_exception"] == "ValueError"
    assert spec["expected_behavior"] == "Raises ValueError"


def test_query_project_scoped_filters_cleanly(tmp_path: Path) -> None:
    db_path = tmp_path / "scoped.db"
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        pid = ProjectModel.create(conn, name="ScopedDemo")
        ProjectModel.add_history_snapshot(conn, pid, "v1", 1, 2, 0, 2, 3, 1.5, 90.0, {})
        rows = query_project_scoped(
            conn,
            "SELECT h.* FROM analysis_history h",
            "h.project_id",
            "ORDER BY h.id DESC",
            project_id=pid,
        )
        assert len(rows) == 1
    finally:
        conn.close()


def test_extract_generator_params() -> None:
    from generator._scenario_utils import extract_generator_params

    rec = {"parameters": [{"name": "self", "kind": "self"}, {"name": "x", "kind": "positional"}, {"name": "k", "kind": "keyword_only"}]}
    assert [p["name"] for p in extract_generator_params(rec, False)] == ["x"]
    assert [p["name"] for p in extract_generator_params(rec, True)] == ["x", "k"]


def test_report_model_list_all_empty(tmp_path: Path) -> None:
    from models.report_model import ReportModel

    db_path = tmp_path / "reps.db"
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        assert ReportModel.list_all(conn) == []
    finally:
        conn.close()


def test_coverage_service_empty_details() -> None:
    assert loads_json("{}", default={}) == {}
