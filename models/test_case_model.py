"""SQLite operations for test_cases table."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from database.db import query_all, query_one


class TestCaseModel:
    """Data access helpers for generated and custom test scenarios."""

    @staticmethod
    def create(conn: sqlite3.Connection, data: dict[str, Any]) -> int:
        cur = conn.execute(
            """
            INSERT INTO test_cases (
                project_id, function_id, suite_id, title, test_function_name, category,
                input_args_json, input_kwargs_json, input_display, expected_behavior,
                expected_value, expected_exception, actual_behavior_note, assertion_code,
                assertion_quality_score, priority, status, covered_branches_json,
                is_duplicate, duplicate_of_id, rationale
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["project_id"],
                data["function_id"],
                data.get("suite_id"),
                data["title"],
                data["test_function_name"],
                data.get("category", "positive"),
                json.dumps(data.get("input_args", [])),
                json.dumps(data.get("input_kwargs", {})),
                data.get("input_display", ""),
                data.get("expected_behavior", ""),
                data.get("expected_value", ""),
                data.get("expected_exception", ""),
                data.get("actual_behavior_note", ""),
                data.get("assertion_code", ""),
                int(data.get("assertion_quality_score", 80)),
                data.get("priority", "medium"),
                data.get("status", "draft"),
                json.dumps(data.get("covered_branches", [])),
                1 if data.get("is_duplicate") else 0,
                data.get("duplicate_of_id"),
                data.get("rationale", ""),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def get_by_id(conn: sqlite3.Connection, test_case_id: int) -> dict[str, Any] | None:
        return query_one(
            conn,
            """
            SELECT tc.*, fn.qualified_name, fn.name AS function_name, pf.relative_path, p.name AS project_name
            FROM test_cases tc
            JOIN functions fn ON fn.id = tc.function_id
            JOIN project_files pf ON pf.id = fn.file_id
            JOIN projects p ON p.id = tc.project_id
            WHERE tc.id = ?
            """,
            (test_case_id,),
        )

    @staticmethod
    def list_by_project(
        conn: sqlite3.Connection,
        project_id: int | None = None,
        category: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if project_id is not None:
            clauses.append("tc.project_id = ?")
            params.append(project_id)
        if category:
            clauses.append("tc.category = ?")
            params.append(category)
        if status:
            clauses.append("tc.status = ?")
            params.append(status)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        return query_all(
            conn,
            f"""
            SELECT tc.*, fn.qualified_name, fn.name AS function_name,
                   fn.cyclomatic_complexity, pf.relative_path, p.name AS project_name
            FROM test_cases tc
            JOIN functions fn ON fn.id = tc.function_id
            JOIN project_files pf ON pf.id = fn.file_id
            JOIN projects p ON p.id = tc.project_id
            {where_sql}
            ORDER BY CASE tc.priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, tc.id ASC
            """,
            params,
        )

    @staticmethod
    def list_by_function(conn: sqlite3.Connection, function_id: int) -> list[dict[str, Any]]:
        return query_all(
            conn,
            "SELECT * FROM test_cases WHERE function_id = ? ORDER BY id ASC",
            (function_id,),
        )

    @staticmethod
    def update(conn: sqlite3.Connection, test_case_id: int, updates: dict[str, Any]) -> None:
        conn.execute(
            """
            UPDATE test_cases
            SET title = ?, test_function_name = ?, category = ?,
                input_args_json = ?, input_kwargs_json = ?, input_display = ?,
                expected_behavior = ?, expected_value = ?, expected_exception = ?,
                actual_behavior_note = ?, assertion_code = ?, assertion_quality_score = ?,
                priority = ?, status = ?, rationale = ?, updated_at = datetime('now')
            WHERE id = ?
            """,
            (
                updates["title"],
                updates["test_function_name"],
                updates["category"],
                json.dumps(updates.get("input_args", [])),
                json.dumps(updates.get("input_kwargs", {})),
                updates.get("input_display", ""),
                updates.get("expected_behavior", ""),
                updates.get("expected_value", ""),
                updates.get("expected_exception", ""),
                updates.get("actual_behavior_note", ""),
                updates.get("assertion_code", ""),
                int(updates.get("assertion_quality_score", 80)),
                updates.get("priority", "medium"),
                updates.get("status", "edited"),
                updates.get("rationale", ""),
                test_case_id,
            ),
        )
        conn.commit()

    @staticmethod
    def update_status(conn: sqlite3.Connection, test_case_id: int, status: str) -> None:
        conn.execute(
            "UPDATE test_cases SET status = ?, updated_at = datetime('now') WHERE id = ?",
            (status, test_case_id),
        )
        conn.commit()

    @staticmethod
    def bulk_approve(conn: sqlite3.Connection, project_id: int) -> int:
        cur = conn.execute(
            """
            UPDATE test_cases
            SET status = 'approved', updated_at = datetime('now')
            WHERE project_id = ? AND status IN ('draft', 'edited') AND is_duplicate = 0
            """,
            (project_id,),
        )
        conn.commit()
        return cur.rowcount

    @staticmethod
    def remove_duplicates(conn: sqlite3.Connection, project_id: int) -> int:
        cur = conn.execute(
            "DELETE FROM test_cases WHERE project_id = ? AND is_duplicate = 1",
            (project_id,),
        )
        conn.commit()
        return cur.rowcount

    @staticmethod
    def delete(conn: sqlite3.Connection, test_case_id: int) -> None:
        conn.execute("DELETE FROM test_cases WHERE id = ?", (test_case_id,))
        conn.commit()
