"""SQLite operations for test_suites and test_executions tables."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from database.db import query_all, query_one


class TestSuiteModel:
    """Data access helpers for Pytest suites and execution records."""

    @staticmethod
    def create_suite(
        conn: sqlite3.Connection,
        project_id: int,
        name: str,
        file_path: str,
        scenario_count: int,
        approved_count: int,
        code_preview: str,
    ) -> int:
        cur = conn.execute(
            """
            INSERT INTO test_suites (
                project_id, name, file_path, framework, scenario_count, approved_count, code_preview
            )
            VALUES (?, ?, ?, 'pytest', ?, ?, ?)
            """,
            (project_id, name, file_path, scenario_count, approved_count, code_preview),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def list_suites(
        conn: sqlite3.Connection, project_id: int | None = None
    ) -> list[dict[str, Any]]:
        if project_id is not None:
            return query_all(
                conn,
                """
                SELECT ts.*, p.name AS project_name
                FROM test_suites ts
                JOIN projects p ON p.id = ts.project_id
                WHERE ts.project_id = ?
                ORDER BY ts.id DESC
                """,
                (project_id,),
            )
        return query_all(
            conn,
            """
            SELECT ts.*, p.name AS project_name
            FROM test_suites ts
            JOIN projects p ON p.id = ts.project_id
            ORDER BY ts.id DESC
            """,
        )

    @staticmethod
    def get_suite_by_id(conn: sqlite3.Connection, suite_id: int) -> dict[str, Any] | None:
        return query_one(
            conn,
            """
            SELECT ts.*, p.name AS project_name
            FROM test_suites ts
            JOIN projects p ON p.id = ts.project_id
            WHERE ts.id = ?
            """,
            (suite_id,),
        )

    @staticmethod
    def create_execution(conn: sqlite3.Connection, data: dict[str, Any]) -> int:
        cur = conn.execute(
            """
            INSERT INTO test_executions (
                project_id, suite_id, run_label, status, total_tests, passed_tests,
                failed_tests, skipped_tests, error_tests, duration_seconds, raw_output, results_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["project_id"],
                data.get("suite_id"),
                data.get("run_label", "Isolated Pytest Run"),
                data.get("status", "passed"),
                int(data.get("total_tests", 0)),
                int(data.get("passed_tests", 0)),
                int(data.get("failed_tests", 0)),
                int(data.get("skipped_tests", 0)),
                int(data.get("error_tests", 0)),
                float(data.get("duration_seconds", 0.0)),
                data.get("raw_output", ""),
                json.dumps(data.get("results", [])),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def list_executions(
        conn: sqlite3.Connection, project_id: int | None = None
    ) -> list[dict[str, Any]]:
        if project_id is not None:
            return query_all(
                conn,
                """
                SELECT te.*, p.name AS project_name
                FROM test_executions te
                JOIN projects p ON p.id = te.project_id
                WHERE te.project_id = ?
                ORDER BY te.id DESC
                """,
                (project_id,),
            )
        return query_all(
            conn,
            """
            SELECT te.*, p.name AS project_name
            FROM test_executions te
            JOIN projects p ON p.id = te.project_id
            ORDER BY te.id DESC
            """,
        )

    @staticmethod
    def get_execution_by_id(conn: sqlite3.Connection, execution_id: int) -> dict[str, Any] | None:
        return query_one(
            conn,
            """
            SELECT te.*, p.name AS project_name
            FROM test_executions te
            JOIN projects p ON p.id = te.project_id
            WHERE te.id = ?
            """,
            (execution_id,),
        )
