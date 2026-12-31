"""SQLite operations for projects and analysis_history tables."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from database.db import query_all, query_one


class ProjectModel:
    """Data access helpers for projects and analysis snapshots."""

    @staticmethod
    def create(
        conn: sqlite3.Connection,
        name: str,
        description: str = "",
        source_type: str = "upload_py",
        root_path: str = "",
        version_label: str = "v1.0",
        status: str = "created",
    ) -> int:
        cur = conn.execute(
            """
            INSERT INTO projects (name, description, source_type, root_path, version_label, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name, description, source_type, root_path, version_label, status),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, project_id: int) -> dict[str, Any] | None:
        return query_one(conn, "SELECT * FROM projects WHERE id = ?", (project_id,))

    @staticmethod
    def list_all(conn: sqlite3.Connection) -> list[dict[str, Any]]:
        return query_all(
            conn,
            """
            SELECT p.*,
                   (SELECT COUNT(*) FROM project_files f WHERE f.project_id = p.id) AS file_count,
                   (SELECT COUNT(*) FROM functions fn WHERE fn.project_id = p.id) AS function_count,
                   (SELECT COUNT(*) FROM test_cases tc WHERE tc.project_id = p.id) AS test_case_count,
                   (SELECT overall_score FROM coverage_results cr
                    WHERE cr.project_id = p.id ORDER BY cr.id DESC LIMIT 1) AS latest_coverage
            FROM projects p
            ORDER BY p.updated_at DESC, p.id DESC
            """,
        )

    @staticmethod
    def update_status(
        conn: sqlite3.Connection,
        project_id: int,
        status: str,
        root_path: str | None = None,
        version_label: str | None = None,
    ) -> None:
        if root_path is not None and version_label is not None:
            conn.execute(
                """
                UPDATE projects
                SET status = ?, root_path = ?, version_label = ?, updated_at = datetime('now')
                WHERE id = ?
                """,
                (status, root_path, version_label, project_id),
            )
        elif root_path is not None:
            conn.execute(
                """
                UPDATE projects
                SET status = ?, root_path = ?, updated_at = datetime('now')
                WHERE id = ?
                """,
                (status, root_path, project_id),
            )
        else:
            conn.execute(
                "UPDATE projects SET status = ?, updated_at = datetime('now') WHERE id = ?",
                (status, project_id),
            )
        conn.commit()

    @staticmethod
    def delete(conn: sqlite3.Connection, project_id: int) -> None:
        conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        conn.commit()

    @staticmethod
    def clear_analysis_artifacts(conn: sqlite3.Connection, project_id: int) -> None:
        """Remove previous scan/analysis items before re-analyzing a project."""
        conn.execute("DELETE FROM recommendations WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM test_cases WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM test_suites WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM functions WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM classes WHERE project_id = ?", (project_id,))
        conn.execute("DELETE FROM project_files WHERE project_id = ?", (project_id,))
        conn.commit()

    @staticmethod
    def add_history_snapshot(
        conn: sqlite3.Connection,
        project_id: int,
        version_tag: str,
        files_scanned: int,
        functions_found: int,
        classes_found: int,
        branches_found: int,
        scenarios_generated: int,
        avg_complexity: float,
        coverage_pct: float,
        snapshot: dict[str, Any],
        summary_note: str = "",
    ) -> int:
        cur = conn.execute(
            """
            INSERT INTO analysis_history (
                project_id, version_tag, files_scanned, functions_found, classes_found,
                branches_found, scenarios_generated, avg_complexity, coverage_pct,
                snapshot_json, summary_note
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                version_tag,
                files_scanned,
                functions_found,
                classes_found,
                branches_found,
                scenarios_generated,
                round(avg_complexity, 2),
                round(coverage_pct, 2),
                json.dumps(snapshot),
                summary_note,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def list_history(
        conn: sqlite3.Connection, project_id: int | None = None
    ) -> list[dict[str, Any]]:
        if project_id is not None:
            return query_all(
                conn,
                """
                SELECT h.*, p.name AS project_name
                FROM analysis_history h
                JOIN projects p ON p.id = h.project_id
                WHERE h.project_id = ?
                ORDER BY h.id DESC
                """,
                (project_id,),
            )
        return query_all(
            conn,
            """
            SELECT h.*, p.name AS project_name
            FROM analysis_history h
            JOIN projects p ON p.id = h.project_id
            ORDER BY h.id DESC
            """,
        )

    @staticmethod
    def get_history_by_id(conn: sqlite3.Connection, history_id: int) -> dict[str, Any] | None:
        return query_one(
            conn,
            """
            SELECT h.*, p.name AS project_name
            FROM analysis_history h
            JOIN projects p ON p.id = h.project_id
            WHERE h.id = ?
            """,
            (history_id,),
        )
