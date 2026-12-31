"""SQLite operations for coverage_results and recommendations tables."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from database.db import query_all, query_one


class CoverageModel:
    """Data access helpers for coverage metrics and prioritized test recommendations."""

    @staticmethod
    def save_coverage(conn: sqlite3.Connection, data: dict[str, Any]) -> int:
        cur = conn.execute(
            """
            INSERT INTO coverage_results (
                project_id, total_functions, tested_functions, function_coverage_pct,
                total_branches, covered_branches, branch_coverage_pct,
                total_lines, covered_lines, line_coverage_pct, overall_score, details_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["project_id"],
                int(data.get("total_functions", 0)),
                int(data.get("tested_functions", 0)),
                float(data.get("function_coverage_pct", 0.0)),
                int(data.get("total_branches", 0)),
                int(data.get("covered_branches", 0)),
                float(data.get("branch_coverage_pct", 0.0)),
                int(data.get("total_lines", 0)),
                int(data.get("covered_lines", 0)),
                float(data.get("line_coverage_pct", 0.0)),
                float(data.get("overall_score", 0.0)),
                json.dumps(data.get("details", {})),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)

    @staticmethod
    def get_latest_by_project(
        conn: sqlite3.Connection, project_id: int
    ) -> dict[str, Any] | None:
        return query_one(
            conn,
            "SELECT * FROM coverage_results WHERE project_id = ? ORDER BY id DESC LIMIT 1",
            (project_id,),
        )

    @staticmethod
    def list_latest_all(conn: sqlite3.Connection) -> list[dict[str, Any]]:
        return query_all(
            conn,
            """
            SELECT cr.*, p.name AS project_name
            FROM coverage_results cr
            JOIN projects p ON p.id = cr.project_id
            WHERE cr.id IN (
                SELECT MAX(id) FROM coverage_results GROUP BY project_id
            )
            ORDER BY cr.overall_score ASC
            """,
        )

    @staticmethod
    def replace_recommendations(
        conn: sqlite3.Connection, project_id: int, items: list[dict[str, Any]]
    ) -> None:
        conn.execute("DELETE FROM recommendations WHERE project_id = ?", (project_id,))
        for rec in items:
            conn.execute(
                """
                INSERT INTO recommendations (
                    project_id, function_id, category, title, description,
                    suggested_input, suggested_expected, priority_score, priority_label, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    rec.get("function_id"),
                    rec.get("category", "missing_test"),
                    rec["title"],
                    rec["description"],
                    rec.get("suggested_input", ""),
                    rec.get("suggested_expected", ""),
                    int(rec.get("priority_score", 50)),
                    rec.get("priority_label", "medium"),
                    rec.get("status", "open"),
                ),
            )
        conn.commit()

    @staticmethod
    def list_recommendations(
        conn: sqlite3.Connection, project_id: int | None = None
    ) -> list[dict[str, Any]]:
        sql = """
            SELECT r.*, p.name AS project_name, fn.qualified_name, pf.relative_path
            FROM recommendations r
            JOIN projects p ON p.id = r.project_id
            LEFT JOIN functions fn ON fn.id = r.function_id
            LEFT JOIN project_files pf ON pf.id = fn.file_id
        """
        if project_id is not None:
            return query_all(
                conn,
                sql + " WHERE r.project_id = ? ORDER BY r.priority_score DESC, r.id ASC",
                (project_id,),
            )
        return query_all(conn, sql + " ORDER BY r.priority_score DESC, r.id ASC")

    @staticmethod
    def update_recommendation_status(
        conn: sqlite3.Connection, rec_id: int, status: str
    ) -> None:
        conn.execute("UPDATE recommendations SET status = ? WHERE id = ?", (status, rec_id))
        conn.commit()

    @staticmethod
    def get_recommendation_by_id(
        conn: sqlite3.Connection, rec_id: int
    ) -> dict[str, Any] | None:
        return query_one(conn, "SELECT * FROM recommendations WHERE id = ?", (rec_id,))
