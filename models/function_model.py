"""SQLite operations for functions table."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from database.db import query_all, query_one


class FunctionModel:
    """Data access helpers for analyzed Python functions and methods."""

    @staticmethod
    def create(conn: sqlite3.Connection, data: dict[str, Any]) -> int:
        cur = conn.execute(
            """
            INSERT INTO functions (
                project_id, file_id, class_id, name, qualified_name, is_method, is_async,
                decorators_json, return_annotation, inferred_return_type, docstring,
                line_start, line_end, source_snippet, cyclomatic_complexity, complexity_rank,
                maintainability_index, loc, condition_count, branch_count, loop_count,
                exception_count, risk_level, conditions_json, branches_json, loops_json,
                exceptions_json, boundaries_json, returns_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["project_id"],
                data["file_id"],
                data.get("class_id"),
                data["name"],
                data["qualified_name"],
                1 if data.get("is_method") else 0,
                1 if data.get("is_async") else 0,
                json.dumps(data.get("decorators", [])),
                data.get("return_annotation", ""),
                data.get("inferred_return_type", "Any"),
                data.get("docstring", ""),
                data.get("line_start", 1),
                data.get("line_end", 1),
                data.get("source_snippet", ""),
                data.get("cyclomatic_complexity", 1),
                data.get("complexity_rank", "A"),
                data.get("maintainability_index", 100.0),
                data.get("loc", 1),
                data.get("condition_count", 0),
                data.get("branch_count", 1),
                data.get("loop_count", 0),
                data.get("exception_count", 0),
                data.get("risk_level", "Low"),
                json.dumps(data.get("conditions", [])),
                json.dumps(data.get("branches", [])),
                json.dumps(data.get("loops", [])),
                json.dumps(data.get("exceptions", [])),
                json.dumps(data.get("boundaries", [])),
                json.dumps(data.get("returns", [])),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, function_id: int) -> dict[str, Any] | None:
        return query_one(
            conn,
            """
            SELECT fn.*, pf.relative_path, pf.file_name, c.name AS class_name, p.name AS project_name,
                   (SELECT COUNT(*) FROM test_cases tc WHERE tc.function_id = fn.id) AS test_count
            FROM functions fn
            JOIN project_files pf ON pf.id = fn.file_id
            JOIN projects p ON p.id = fn.project_id
            LEFT JOIN classes c ON c.id = fn.class_id
            WHERE fn.id = ?
            """,
            (function_id,),
        )

    @staticmethod
    def list_by_project(
        conn: sqlite3.Connection, project_id: int | None = None
    ) -> list[dict[str, Any]]:
        base_sql = """
            SELECT fn.*, pf.relative_path, pf.file_name, c.name AS class_name, p.name AS project_name,
                   (SELECT COUNT(*) FROM test_cases tc WHERE tc.function_id = fn.id) AS test_count,
                   (SELECT COUNT(*) FROM test_cases tc WHERE tc.function_id = fn.id AND tc.status = 'approved') AS approved_count
            FROM functions fn
            JOIN project_files pf ON pf.id = fn.file_id
            JOIN projects p ON p.id = fn.project_id
            LEFT JOIN classes c ON c.id = fn.class_id
        """
        if project_id is not None:
            return query_all(
                conn,
                base_sql + " WHERE fn.project_id = ? ORDER BY pf.relative_path ASC, fn.line_start ASC",
                (project_id,),
            )
        return query_all(
            conn,
            base_sql + " ORDER BY p.id DESC, pf.relative_path ASC, fn.line_start ASC",
        )
