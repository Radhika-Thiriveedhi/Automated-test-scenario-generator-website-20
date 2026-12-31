"""SQLite connection and schema initialization utilities for TestForge."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Iterable

from flask import current_app, g


SCHEMA_FILE = Path(__file__).resolve().parent / "schema.sql"


def get_connection(db_path: str | Path) -> sqlite3.Connection:
    """Open a SQLite connection with row access by column name and foreign keys enabled."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


def get_db() -> sqlite3.Connection:
    """Return the request-scoped SQLite connection from Flask's g object."""
    if "db" not in g:
        g.db = get_connection(current_app.config["DATABASE_PATH"])
    return g.db


def close_db(_exception: BaseException | None = None) -> None:
    """Close the request-scoped SQLite connection if present."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(db_path: str | Path) -> None:
    """Initialize SQLite tables from database/schema.sql."""
    conn = get_connection(db_path)
    try:
        schema_sql = SCHEMA_FILE.read_text(encoding="utf-8")
        conn.executescript(schema_sql)
        conn.commit()
    finally:
        conn.close()


def query_all(
    conn: sqlite3.Connection, sql: str, params: Iterable[Any] = ()
) -> list[dict[str, Any]]:
    """Execute a SELECT query and return rows as plain dictionaries."""
    cur = conn.execute(sql, tuple(params))
    return [dict(row) for row in cur.fetchall()]


def query_one(
    conn: sqlite3.Connection, sql: str, params: Iterable[Any] = ()
) -> dict[str, Any] | None:
    """Execute a SELECT query and return a single dictionary or None."""
    cur = conn.execute(sql, tuple(params))
    row = cur.fetchone()
    return dict(row) if row is not None else None


def query_scalar(conn: sqlite3.Connection, sql: str, params: Iterable[Any] = ()) -> Any:
    """Execute a single-value scalar query and return the first column or None."""
    cur = conn.execute(sql, tuple(params))
    row = cur.fetchone()
    return row[0] if row is not None else None


def query_project_scoped(
    conn: sqlite3.Connection,
    select_from_sql: str,
    where_column: str,
    order_all_sql: str,
    project_id: int | None = None,
    order_project_sql: str | None = None,
) -> list[dict[str, Any]]:
    """Run a JOIN/SELECT query optionally filtered by project_id."""
    if project_id is not None:
        order_clause = order_project_sql or order_all_sql
        return query_all(conn, f"{select_from_sql} WHERE {where_column} = ? {order_clause}", (project_id,))
    return query_all(conn, f"{select_from_sql} {order_all_sql}")


__all__ = [
    "close_db",
    "get_connection",
    "get_db",
    "init_db",
    "query_all",
    "query_one",
    "query_project_scoped",
    "query_scalar",
]
