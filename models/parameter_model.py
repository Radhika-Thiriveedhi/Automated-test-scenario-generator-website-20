"""SQLite operations for parameters table."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from database.db import query_all


class ParameterModel:
    """Data access helpers for extracted function parameters."""

    @staticmethod
    def create_many(
        conn: sqlite3.Connection, function_id: int, params: list[dict[str, Any]]
    ) -> None:
        for idx, param in enumerate(params):
            conn.execute(
                """
                INSERT INTO parameters (
                    function_id, name, position, kind, type_annotation,
                    inferred_type, has_default, default_value, constraints_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    function_id,
                    param["name"],
                    param.get("position", idx),
                    param.get("kind", "positional"),
                    param.get("type_annotation", ""),
                    param.get("inferred_type", "any"),
                    1 if param.get("has_default") else 0,
                    str(param.get("default_value", "")) if param.get("has_default") else "",
                    json.dumps(param.get("constraints", [])),
                ),
            )
        conn.commit()

    @staticmethod
    def list_by_function(conn: sqlite3.Connection, function_id: int) -> list[dict[str, Any]]:
        return query_all(
            conn,
            "SELECT * FROM parameters WHERE function_id = ? ORDER BY position ASC",
            (function_id,),
        )

    @staticmethod
    def list_all(conn: sqlite3.Connection, project_id: int | None = None) -> list[dict[str, Any]]:
        sql = """
            SELECT pr.*, fn.qualified_name, fn.project_id, pf.relative_path, p.name AS project_name
            FROM parameters pr
            JOIN functions fn ON fn.id = pr.function_id
            JOIN project_files pf ON pf.id = fn.file_id
            JOIN projects p ON p.id = fn.project_id
        """
        if project_id is not None:
            return query_all(
                conn,
                sql + " WHERE fn.project_id = ? ORDER BY fn.qualified_name ASC, pr.position ASC",
                (project_id,),
            )
        return query_all(
            conn,
            sql + " ORDER BY p.id DESC, fn.qualified_name ASC, pr.position ASC",
        )
