"""SQLite foreign-key cascade and model persistence tests."""

from __future__ import annotations

from pathlib import Path

from database.db import get_connection, init_db
from models.coverage_model import CoverageModel
from models.project_model import ProjectModel


def test_project_delete_cascades_coverage_and_history(tmp_path: Path) -> None:
    db_path = tmp_path / "cascade.db"
    init_db(db_path)
    conn = get_connection(db_path)
    try:
        pid = ProjectModel.create(conn, name="CascadeDemo")
        CoverageModel.save_coverage(conn, {"project_id": pid, "overall_score": 82.5})
        ProjectModel.add_history_snapshot(conn, pid, "v1", 1, 1, 0, 1, 2, 1.0, 82.5, {})
        assert CoverageModel.get_latest_by_project(conn, pid) is not None
        ProjectModel.delete(conn, pid)
        assert CoverageModel.get_latest_by_project(conn, pid) is None
        assert ProjectModel.list_history(conn, pid) == []
    finally:
        conn.close()
