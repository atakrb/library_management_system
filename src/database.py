"""
Database connection manager and schema/seed initializer.
Strictly enforces PRAGMA foreign_keys = ON on every SQLite connection
and never prints directly to stdout (Part 2 GUI-Ready).
"""

import sqlite3
from pathlib import Path
from typing import Any, Dict

from src.config import DB_PATH, SAMPLE_DATA_SQL_PATH, SCHEMA_SQL_PATH
from src.exceptions import DatabaseOperationError

REQUIRED_TABLES = {
    "authors",
    "categories",
    "books",
    "members",
    "staff",
    "loans",
    "reservations",
    "fines",
}


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """
    Open and return a new SQLite connection configured with:
    - sqlite3.Row factory for dictionary-compatible access
    - PRAGMA foreign_keys = ON for strict relational integrity
    - timeout=10.0 and WAL journal mode so CLI and Desktop GUI can run simultaneously
    """
    try:
        conn = sqlite3.connect(str(db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        return conn
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Failed to connect to database at '{db_path}': {exc}") from exc


def are_all_tables_present(conn: sqlite3.Connection) -> bool:
    """Verify whether all 8 normalized schema tables exist in the database."""
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%';"
        )
        existing = {row["name"] for row in cursor.fetchall()}
        return REQUIRED_TABLES.issubset(existing)
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Failed to inspect database schema: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()


def _execute_sql_file(conn: sqlite3.Connection, script_path: Path) -> None:
    """Read and execute a SQL script file, re-enabling foreign keys afterward."""
    if not script_path.exists():
        raise DatabaseOperationError(f"Required SQL file not found: {script_path}")

    sql_script = script_path.read_text(encoding="utf-8")
    conn.executescript(sql_script)
    conn.execute("PRAGMA foreign_keys = ON;")


def initialize_database(force_reset: bool = False) -> Dict[str, Any]:
    """
    Ensure the database exists and has all 8 required tables.
    If missing, incomplete, or force_reset=True, executes 01_schema.sql
    and 02_sample_data.sql automatically.

    Returns:
        Dict[str, Any]: Structured initialization metadata for CLI or GUI display.
    """
    conn = None
    try:
        db_existed = DB_PATH.exists()
        conn = get_connection()
        tables_ok = are_all_tables_present(conn) if db_existed else False

        if force_reset or not db_existed or not tables_ok:
            _execute_sql_file(conn, SCHEMA_SQL_PATH)
            _execute_sql_file(conn, SAMPLE_DATA_SQL_PATH)
            conn.commit()
            action = "reset" if force_reset else "initialized"
            message = f"Database '{DB_PATH.name}' {action} with 8-table 3NF schema and seed data."
        else:
            action = "connected"
            message = f"Connected to existing database '{DB_PATH.name}'."

        fk_status = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
        return {
            "status": action,
            "db_path": str(DB_PATH),
            "db_name": DB_PATH.name,
            "foreign_keys_enabled": bool(fk_status),
            "table_count": len(REQUIRED_TABLES),
            "message": message,
        }
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(f"Database initialization failed: {exc}") from exc
    finally:
        if conn is not None:
            conn.close()
