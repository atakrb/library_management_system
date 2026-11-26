"""
People Repository (members and staff).
Encapsulates parameterized CRUD and search queries for library members and staff.
Never prints or reads from stdin; returns structured dicts or raises domain exceptions.
"""

import sqlite3
from typing import Any, Dict, List, Optional

from src.database import get_connection
from src.exceptions import (
    DatabaseOperationError,
    DuplicateRecordError,
    ForeignKeyConstraintError,
    NotFoundError,
)


def _rows_to_dicts(rows: List[sqlite3.Row]) -> List[Dict[str, Any]]:
    """Convert sqlite3.Row objects into standard Python dictionaries."""
    return [dict(row) for row in rows]


# ============================================================================
# 1. MEMBERS QUERIES & CRUD
# ============================================================================

def get_all_members() -> List[Dict[str, Any]]:
    """
    Retrieve all members with aggregated counts of active loans, total loans,
    active reservations, and unpaid fine balances.
    """
    conn = None
    cursor = None
    query = """
        SELECT
            m.member_id,
            m.first_name,
            m.last_name,
            (m.first_name || ' ' || m.last_name) AS full_name,
            m.email,
            COALESCE(m.phone, 'N/A') AS phone,
            m.membership_tier,
            m.membership_date,
            m.status,
            (
                SELECT COUNT(*)
                FROM loans l
                WHERE l.member_id = m.member_id AND l.status IN ('Borrowed', 'Overdue')
            ) AS active_loans,
            (
                SELECT COUNT(*)
                FROM loans l
                WHERE l.member_id = m.member_id
            ) AS total_loans,
            (
                SELECT COALESCE(SUM(f.amount), 0.0)
                FROM fines f
                WHERE f.member_id = m.member_id AND f.status = 'Unpaid'
            ) AS unpaid_fines
        FROM members m
        ORDER BY m.member_id ASC;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query)
        return _rows_to_dicts(cursor.fetchall())
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error retrieving members: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def get_member_by_id(member_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve a single member by member_id with active loan count and unpaid fine total."""
    conn = None
    cursor = None
    query = """
        SELECT
            m.member_id,
            m.first_name,
            m.last_name,
            (m.first_name || ' ' || m.last_name) AS full_name,
            m.email,
            COALESCE(m.phone, 'N/A') AS phone,
            m.membership_tier,
            m.membership_date,
            m.status,
            (
                SELECT COUNT(*)
                FROM loans l
                WHERE l.member_id = m.member_id AND l.status IN ('Borrowed', 'Overdue')
            ) AS active_loans,
            (
                SELECT COUNT(*)
                FROM loans l
                WHERE l.member_id = m.member_id
            ) AS total_loans,
            (
                SELECT COALESCE(SUM(f.amount), 0.0)
                FROM fines f
                WHERE f.member_id = m.member_id AND f.status = 'Unpaid'
            ) AS unpaid_fines
        FROM members m
        WHERE m.member_id = ?;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (member_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error retrieving member #{member_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def search_members(keyword: str) -> List[Dict[str, Any]]:
    """Parameterized search for members by name, email, phone, or membership tier."""
    conn = None
    cursor = None
    pattern = f"%{keyword.strip()}%"
    query = """
        SELECT
            m.member_id,
            (m.first_name || ' ' || m.last_name) AS full_name,
            m.email,
            COALESCE(m.phone, 'N/A') AS phone,
            m.membership_tier,
            m.membership_date,
            m.status,
            (
                SELECT COUNT(*)
                FROM loans l
                WHERE l.member_id = m.member_id AND l.status IN ('Borrowed', 'Overdue')
            ) AS active_loans,
            (
                SELECT COALESCE(SUM(f.amount), 0.0)
                FROM fines f
                WHERE f.member_id = m.member_id AND f.status = 'Unpaid'
            ) AS unpaid_fines
        FROM members m
        WHERE (m.first_name || ' ' || m.last_name) LIKE ?
           OR m.email LIKE ?
           OR COALESCE(m.phone, '') LIKE ?
           OR m.membership_tier LIKE ?
        ORDER BY m.member_id ASC;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (pattern, pattern, pattern, pattern))
        return _rows_to_dicts(cursor.fetchall())
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error searching members: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def add_member(
    first_name: str,
    last_name: str,
    email: str,
    phone: Optional[str] = None,
    membership_tier: str = "Student",
    status: str = "Active",
) -> int:
    """Insert a new member using a parameterized INSERT statement and return new member_id."""
    conn = None
    cursor = None
    query = """
        INSERT INTO members (first_name, last_name, email, phone, membership_tier, status)
        VALUES (?, ?, ?, ?, ?, ?);
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            query,
            (first_name, last_name, email, phone, membership_tier, status),
        )
        conn.commit()
        return int(cursor.lastrowid)
    except sqlite3.IntegrityError as exc:
        if conn is not None:
            conn.rollback()
        if "unique" in str(exc).lower():
            raise DuplicateRecordError(f"A member with email '{email}' is already registered.") from exc
        raise DatabaseOperationError(f"Integrity error while registering member: {exc}") from exc
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(f"Database error while registering member: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def update_member_status(member_id: int, new_status: str) -> None:
    """Update a member's status ('Active' or 'Suspended')."""
    conn = None
    cursor = None
    query = "UPDATE members SET status = ? WHERE member_id = ?;"
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (new_status, member_id))
        if cursor.rowcount == 0:
            conn.rollback()
            raise NotFoundError(f"Member ID #{member_id} does not exist.")
        conn.commit()
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(f"Error updating member #{member_id} status: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def delete_member(member_id: int) -> None:
    """
    Delete a member by ID.
    Demonstrates ON DELETE RESTRICT Foreign Key constraint enforcement when a member
    has linked records in loans, reservations, or fines.
    """
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM members WHERE member_id = ?;", (member_id,))
        if cursor.rowcount == 0:
            conn.rollback()
            raise NotFoundError(f"Member ID #{member_id} does not exist.")
        conn.commit()
    except sqlite3.IntegrityError as exc:
        if conn is not None:
            conn.rollback()
        raise ForeignKeyConstraintError(
            f"Cannot delete Member ID #{member_id} because they have linked loan, reservation, "
            "or fine records in the database (Foreign Key ON DELETE RESTRICT)."
        ) from exc
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(f"Error deleting member #{member_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


# ============================================================================
# 2. STAFF QUERIES & CRUD
# ============================================================================

def get_all_staff() -> List[Dict[str, Any]]:
    """Retrieve all library staff members along with the count of loans they processed."""
    conn = None
    cursor = None
    query = """
        SELECT
            s.staff_id,
            s.first_name,
            s.last_name,
            (s.first_name || ' ' || s.last_name) AS full_name,
            s.email,
            s.role,
            s.hire_date,
            COUNT(l.loan_id) AS loans_processed
        FROM staff s
        LEFT JOIN loans l ON s.staff_id = l.staff_id
        GROUP BY s.staff_id
        ORDER BY s.staff_id ASC;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query)
        return _rows_to_dicts(cursor.fetchall())
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error retrieving staff list: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def get_staff_by_id(staff_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve a single staff member by primary key."""
    conn = None
    cursor = None
    query = """
        SELECT
            staff_id,
            first_name,
            last_name,
            (first_name || ' ' || last_name) AS full_name,
            email,
            role,
            hire_date
        FROM staff
        WHERE staff_id = ?;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (staff_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error retrieving staff #{staff_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()
