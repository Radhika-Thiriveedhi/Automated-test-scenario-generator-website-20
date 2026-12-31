"""SQLite operations for project_files table."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from database.db import query_all, query_one


class FileModel:
    """Data access helpers for scanned Python source files."""

    @staticmethod
    def create(
        conn: sqlite3.Connection,
        project_id: int,
        relative_path: str,
        file_name: str,
        size_bytes: int,
        line_count: int,
        sha256_hash: str,
        imports: list[str],
        syntax_valid: bool = True,
        syntax_error: str = "",
        is_test_file: bool = False,
    ) -> int:
        cur = conn.execute(
            """
            INSERT INTO project_files (
                project_id, relative_path, file_name, size_bytes, line_count,
                sha256_hash, imports_json, syntax_valid, syntax_error, is_test_file
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                relative_path,
                file_name,
                size_bytes,
                line_count,
                sha256_hash,
                json.dumps(imports),
                1 if syntax_valid else 0,
                syntax_error,
                1 if is_test_file else 0,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def list_by_project(conn: sqlite3.Connection, project_id: int) -> list[dict[str, Any]]:
        return query_all(
            conn,
            """
            SELECT pf.*,
                   (SELECT COUNT(*) FROM functions fn WHERE fn.file_id = pf.id) AS function_count,
                   (SELECT COUNT(*) FROM classes c WHERE c.file_id = pf.id) AS class_count
            FROM project_files pf
            WHERE pf.project_id = ?
            ORDER BY pf.relative_path ASC
            """,
            (project_id,),
        )

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, file_id: int) -> dict[str, Any] | None:
        return query_one(conn, "SELECT * FROM project_files WHERE id = ?", (file_id,))
