"""SQLite operations for reports table."""

from __future__ import annotations

import sqlite3
from typing import Any

from database.db import query_one, query_project_scoped


class ReportModel:
    """Data access helpers for exported PDF reports and test summary artifacts."""

    @staticmethod
    def create(
        conn: sqlite3.Connection,
        project_id: int,
        report_type: str,
        title: str,
        file_path: str,
        file_size: int,
    ) -> int:
        cur = conn.execute(
            """
            INSERT INTO reports (project_id, report_type, title, file_path, file_size)
            VALUES (?, ?, ?, ?, ?)
            """,
            (project_id, report_type, title, file_path, file_size),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def list_all(conn: sqlite3.Connection, project_id: int | None = None) -> list[dict[str, Any]]:
        return query_project_scoped(
            conn,
            """
            SELECT rp.*, p.name AS project_name
            FROM reports rp
            JOIN projects p ON p.id = rp.project_id
            """,
            "rp.project_id",
            "ORDER BY rp.id DESC",
            project_id=project_id,
        )

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, report_id: int) -> dict[str, Any] | None:
        return query_one(
            conn,
            """
            SELECT rp.*, p.name AS project_name
            FROM reports rp
            JOIN projects p ON p.id = rp.project_id
            WHERE rp.id = ?
            """,
            (report_id,),
        )
