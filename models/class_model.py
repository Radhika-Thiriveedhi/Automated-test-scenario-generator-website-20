"""SQLite operations for classes table."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from database.db import query_all


class ClassModel:
    """Data access helpers for extracted Python classes."""

    @staticmethod
    def create(
        conn: sqlite3.Connection,
        project_id: int,
        file_id: int,
        name: str,
        base_classes: list[str],
        decorators: list[str],
        docstring: str,
        line_start: int,
        line_end: int,
        method_count: int,
    ) -> int:
        cur = conn.execute(
            """
            INSERT INTO classes (
                project_id, file_id, name, base_classes_json, decorators_json,
                docstring, line_start, line_end, method_count
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                file_id,
                name,
                json.dumps(base_classes),
                json.dumps(decorators),
                docstring,
                line_start,
                line_end,
                method_count,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def list_by_project(
        conn: sqlite3.Connection, project_id: int | None = None
    ) -> list[dict[str, Any]]:
        if project_id is not None:
            return query_all(
                conn,
                """
                SELECT c.*, pf.relative_path, p.name AS project_name
                FROM classes c
                JOIN project_files pf ON pf.id = c.file_id
                JOIN projects p ON p.id = c.project_id
                WHERE c.project_id = ?
                ORDER BY pf.relative_path ASC, c.line_start ASC
                """,
                (project_id,),
            )
        return query_all(
            conn,
            """
            SELECT c.*, pf.relative_path, p.name AS project_name
            FROM classes c
            JOIN project_files pf ON pf.id = c.file_id
            JOIN projects p ON p.id = c.project_id
            ORDER BY p.id DESC, pf.relative_path ASC, c.line_start ASC
            """,
        )
