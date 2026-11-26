"""
Circulation & Analytics Repository (loans, returns, reservations, fines, statistics).
Executes multi-table JOIN queries and atomic multi-step transactions.
Never prints or reads user input directly.
"""

import sqlite3
from typing import Any, Dict, List, Optional

from src.database import get_connection
from src.exceptions import (
    BusinessRuleError,
    DatabaseOperationError,
    NotFoundError,
)


def _rows_to_dicts(rows: List[sqlite3.Row]) -> List[Dict[str, Any]]:
    """Convert sqlite3.Row objects into standard Python dictionaries."""
    return [dict(row) for row in rows]


# ============================================================================
# 1. LOANS & RETURNS (TRANSACTIONAL WORKFLOWS)
# ============================================================================

def get_loans(active_only: bool = False) -> List[Dict[str, Any]]:
    """
    Retrieve loans joined across 4 tables: loans, books, members, and staff.
    If active_only is True, filters to 'Borrowed' and 'Overdue' loans.
    """
    conn = None
    cursor = None
    where_clause = "WHERE l.status IN ('Borrowed', 'Overdue')" if active_only else ""
    query = f"""
        SELECT
            l.loan_id,
            l.book_id,
            b.isbn,
            b.title AS book_title,
            l.member_id,
            (m.first_name || ' ' || m.last_name) AS member_name,
            m.email AS member_email,
            m.membership_tier,
            l.staff_id,
            (s.first_name || ' ' || s.last_name) AS staff_name,
            l.loan_date,
            l.due_date,
            l.return_date,
            l.status,
            COALESCE(f.amount, 0.0) AS fine_amount,
            COALESCE(f.status, 'None') AS fine_status
        FROM loans l
        INNER JOIN books b   ON l.book_id = b.book_id
        INNER JOIN members m ON l.member_id = m.member_id
        INNER JOIN staff s   ON l.staff_id = s.staff_id
        LEFT JOIN fines f    ON l.loan_id = f.loan_id
        {where_clause}
        ORDER BY
            CASE l.status
                WHEN 'Overdue'  THEN 1
                WHEN 'Borrowed' THEN 2
                ELSE 3
            END,
            l.due_date ASC,
            l.loan_id DESC;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query)
        return _rows_to_dicts(cursor.fetchall())
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error retrieving loans: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def get_loan_by_id(loan_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve a single loan record joined with book and member details."""
    conn = None
    cursor = None
    query = """
        SELECT
            l.loan_id,
            l.book_id,
            b.title AS book_title,
            l.member_id,
            (m.first_name || ' ' || m.last_name) AS member_name,
            l.staff_id,
            l.loan_date,
            l.due_date,
            l.return_date,
            l.status
        FROM loans l
        INNER JOIN books b   ON l.book_id = b.book_id
        INNER JOIN members m ON l.member_id = m.member_id
        WHERE l.loan_id = ?;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (loan_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error fetching loan #{loan_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def has_active_loan_for_book(member_id: int, book_id: int) -> bool:
    """Check whether a member currently has an unreturned copy of the specified book."""
    conn = None
    cursor = None
    query = """
        SELECT COUNT(*) AS cnt
        FROM loans
        WHERE member_id = ?
          AND book_id = ?
          AND status IN ('Borrowed', 'Overdue');
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (member_id, book_id))
        row = cursor.fetchone()
        return bool(row and row["cnt"] > 0)
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error checking active loans: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def create_loan_transaction(
    book_id: int,
    member_id: int,
    staff_id: int,
    loan_date: str,
    due_date: str,
) -> int:
    """
    Atomically issue a book loan in a single SQLite transaction:
    1. Decrement books.available_copies by 1 (verifying available_copies > 0).
    2. Insert the new loan record with status 'Borrowed'.
    3. If the member had an 'Active' reservation for this book, mark it 'Fulfilled'.
    """
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # 1. Decrement available_copies safely
        cursor.execute(
            """
            UPDATE books
            SET available_copies = available_copies - 1
            WHERE book_id = ? AND available_copies > 0;
            """,
            (book_id,),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            raise BusinessRuleError(f"Book ID #{book_id} has no available copies for borrowing.")

        # 2. Insert loan record
        cursor.execute(
            """
            INSERT INTO loans (book_id, member_id, staff_id, loan_date, due_date, status)
            VALUES (?, ?, ?, ?, ?, 'Borrowed');
            """,
            (book_id, member_id, staff_id, loan_date, due_date),
        )
        new_loan_id = int(cursor.lastrowid)

        # 3. Fulfill any active reservation by this member for this book
        cursor.execute(
            """
            UPDATE reservations
            SET status = 'Fulfilled'
            WHERE book_id = ? AND member_id = ? AND status = 'Active';
            """,
            (book_id, member_id),
        )

        conn.commit()
        return new_loan_id
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(f"Transaction failed while issuing loan: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def complete_return_transaction(
    loan_id: int,
    book_id: int,
    member_id: int,
    return_date: str,
    fine_amount: float = 0.0,
) -> Optional[int]:
    """
    Atomically process a book return in a single SQLite transaction:
    1. Update loans.status = 'Returned' and set return_date.
    2. Increment books.available_copies by 1.
    3. If fine_amount > 0, insert or update an 'Unpaid' fine record in fines.

    Returns:
        Optional[int]: fine_id if a fine was created/updated, otherwise None.
    """
    conn = None
    cursor = None
    fine_id: Optional[int] = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # 1. Mark loan as Returned
        cursor.execute(
            """
            UPDATE loans
            SET status = 'Returned',
                return_date = ?
            WHERE loan_id = ? AND status IN ('Borrowed', 'Overdue');
            """,
            (return_date, loan_id),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            raise BusinessRuleError(f"Loan ID #{loan_id} is either not found or already returned.")

        # 2. Increment available copies
        cursor.execute(
            """
            UPDATE books
            SET available_copies = available_copies + 1
            WHERE book_id = ?;
            """,
            (book_id,),
        )

        # 3. Record or update late fine if applicable
        if fine_amount > 0:
            cursor.execute("SELECT fine_id, status FROM fines WHERE loan_id = ?;", (loan_id,))
            existing_fine = cursor.fetchone()
            if existing_fine:
                fine_id = int(existing_fine["fine_id"])
                if existing_fine["status"] == "Unpaid":
                    cursor.execute(
                        "UPDATE fines SET amount = ?, issued_date = ? WHERE fine_id = ?;",
                        (round(fine_amount, 2), return_date, fine_id),
                    )
            else:
                cursor.execute(
                    """
                    INSERT INTO fines (loan_id, member_id, amount, issued_date, status)
                    VALUES (?, ?, ?, ?, 'Unpaid');
                    """,
                    (loan_id, member_id, round(fine_amount, 2), return_date),
                )
                fine_id = int(cursor.lastrowid)

        conn.commit()
        return fine_id
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(f"Transaction failed while returning loan #{loan_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


# ============================================================================
# 2. RESERVATIONS QUERIES & CRUD
# ============================================================================

def get_all_reservations(active_only: bool = False) -> List[Dict[str, Any]]:
    """Retrieve reservations joined with book and member details."""
    conn = None
    cursor = None
    where_clause = "WHERE r.status = 'Active'" if active_only else ""
    query = f"""
        SELECT
            r.reservation_id,
            r.book_id,
            b.isbn,
            b.title AS book_title,
            b.available_copies,
            r.member_id,
            (m.first_name || ' ' || m.last_name) AS member_name,
            m.email AS member_email,
            r.reservation_date,
            r.expiry_date,
            r.status
        FROM reservations r
        INNER JOIN books b   ON r.book_id = b.book_id
        INNER JOIN members m ON r.member_id = m.member_id
        {where_clause}
        ORDER BY
            CASE r.status WHEN 'Active' THEN 1 ELSE 2 END,
            r.reservation_date ASC;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query)
        return _rows_to_dicts(cursor.fetchall())
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error retrieving reservations: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def has_active_reservation(member_id: int, book_id: int) -> bool:
    """Check if the member already has an active reservation for this book."""
    conn = None
    cursor = None
    query = """
        SELECT COUNT(*) AS cnt
        FROM reservations
        WHERE member_id = ? AND book_id = ? AND status = 'Active';
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (member_id, book_id))
        row = cursor.fetchone()
        return bool(row and row["cnt"] > 0)
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error checking reservation: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def add_reservation(
    book_id: int,
    member_id: int,
    reservation_date: str,
    expiry_date: str,
) -> int:
    """Create a new book reservation record."""
    conn = None
    cursor = None
    query = """
        INSERT INTO reservations (book_id, member_id, reservation_date, expiry_date, status)
        VALUES (?, ?, ?, ?, 'Active');
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (book_id, member_id, reservation_date, expiry_date))
        conn.commit()
        return int(cursor.lastrowid)
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(f"Error creating reservation: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def update_reservation_status(reservation_id: int, new_status: str) -> None:
    """Update the status of an existing reservation ('Cancelled', 'Fulfilled', 'Expired')."""
    conn = None
    cursor = None
    query = "UPDATE reservations SET status = ? WHERE reservation_id = ?;"
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (new_status, reservation_id))
        if cursor.rowcount == 0:
            conn.rollback()
            raise NotFoundError(f"Reservation ID #{reservation_id} was not found.")
        conn.commit()
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(f"Error updating reservation #{reservation_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


# ============================================================================
# 3. FINES QUERIES & SETTLEMENT
# ============================================================================

def get_all_fines(unpaid_only: bool = False) -> List[Dict[str, Any]]:
    """Retrieve all fines joined with loan, book, and member details."""
    conn = None
    cursor = None
    where_clause = "WHERE f.status = 'Unpaid'" if unpaid_only else ""
    query = f"""
        SELECT
            f.fine_id,
            f.loan_id,
            b.title AS book_title,
            f.member_id,
            (m.first_name || ' ' || m.last_name) AS member_name,
            m.email AS member_email,
            f.amount,
            f.issued_date,
            f.paid_date,
            f.status
        FROM fines f
        INNER JOIN loans l   ON f.loan_id = l.loan_id
        INNER JOIN books b   ON l.book_id = b.book_id
        INNER JOIN members m ON f.member_id = m.member_id
        {where_clause}
        ORDER BY
            CASE f.status WHEN 'Unpaid' THEN 1 ELSE 2 END,
            f.issued_date DESC;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query)
        return _rows_to_dicts(cursor.fetchall())
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error retrieving fines: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def get_fine_by_id(fine_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve a single fine record by fine_id."""
    conn = None
    cursor = None
    query = """
        SELECT
            f.fine_id,
            f.loan_id,
            b.title AS book_title,
            f.member_id,
            (m.first_name || ' ' || m.last_name) AS member_name,
            f.amount,
            f.issued_date,
            f.paid_date,
            f.status
        FROM fines f
        INNER JOIN loans l   ON f.loan_id = l.loan_id
        INNER JOIN books b   ON l.book_id = b.book_id
        INNER JOIN members m ON f.member_id = m.member_id
        WHERE f.fine_id = ?;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (fine_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error retrieving fine #{fine_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def settle_fine(fine_id: int, new_status: str, paid_date: str) -> None:
    """Mark an unpaid fine as 'Paid' or 'Waived' with the settlement date."""
    conn = None
    cursor = None
    query = """
        UPDATE fines
        SET status = ?,
            paid_date = ?
        WHERE fine_id = ?;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (new_status, paid_date, fine_id))
        if cursor.rowcount == 0:
            conn.rollback()
            raise NotFoundError(f"Fine ID #{fine_id} does not exist.")
        conn.commit()
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(f"Error settling fine #{fine_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


# ============================================================================
# 4. DASHBOARD ANALYTICS & AGGREGATION QUERIES
# ============================================================================

def get_dashboard_KPIs() -> Dict[str, Any]:
    """Compute high-level KPI metrics across all 8 database tables."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM books) AS total_titles,
                (SELECT COALESCE(SUM(total_copies), 0) FROM books) AS total_physical_copies,
                (SELECT COALESCE(SUM(available_copies), 0) FROM books) AS available_physical_copies,
                (SELECT COUNT(*) FROM authors) AS total_authors,
                (SELECT COUNT(*) FROM categories) AS total_categories,
                (SELECT COUNT(*) FROM members WHERE status = 'Active') AS active_members,
                (SELECT COUNT(*) FROM members WHERE status = 'Suspended') AS suspended_members,
                (SELECT COUNT(*) FROM staff) AS total_staff,
                (SELECT COUNT(*) FROM loans WHERE status = 'Borrowed') AS borrowed_loans,
                (SELECT COUNT(*) FROM loans WHERE status = 'Overdue') AS overdue_loans,
                (SELECT COUNT(*) FROM loans WHERE status = 'Returned') AS returned_loans,
                (SELECT COUNT(*) FROM reservations WHERE status = 'Active') AS active_reservations,
                (SELECT COALESCE(SUM(amount), 0.0) FROM fines WHERE status = 'Unpaid') AS unpaid_fines_total,
                (SELECT COALESCE(SUM(amount), 0.0) FROM fines WHERE status = 'Paid') AS collected_fines_total;
            """
        )
        row = cursor.fetchone()
        return dict(row) if row else {}
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error computing dashboard KPIs: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def get_top_borrowed_books(limit: int = 5) -> List[Dict[str, Any]]:
    """Aggregate the most frequently borrowed books using GROUP BY and COUNT."""
    conn = None
    cursor = None
    query = """
        SELECT
            b.book_id,
            b.isbn,
            b.title,
            (a.first_name || ' ' || a.last_name) AS author_name,
            c.category_name,
            COUNT(l.loan_id) AS times_borrowed,
            b.available_copies,
            b.total_copies
        FROM books b
        INNER JOIN authors a    ON b.author_id = a.author_id
        INNER JOIN categories c ON b.category_id = c.category_id
        LEFT JOIN loans l       ON b.book_id = l.book_id
        GROUP BY b.book_id
        ORDER BY times_borrowed DESC, b.title ASC
        LIMIT ?;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (limit,))
        return _rows_to_dicts(cursor.fetchall())
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error fetching top borrowed books: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def get_category_distribution() -> List[Dict[str, Any]]:
    """Aggregate book inventory and circulation metrics grouped by category."""
    conn = None
    cursor = None
    query = """
        SELECT
            c.category_id,
            c.category_name,
            COUNT(DISTINCT b.book_id) AS distinct_titles,
            COALESCE(SUM(b.total_copies), 0) AS total_copies,
            COALESCE(SUM(b.available_copies), 0) AS available_copies,
            COUNT(l.loan_id) AS total_loans
        FROM categories c
        LEFT JOIN books b ON c.category_id = b.category_id
        LEFT JOIN loans l ON b.book_id = l.book_id
        GROUP BY c.category_id
        ORDER BY total_loans DESC, distinct_titles DESC;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query)
        return _rows_to_dicts(cursor.fetchall())
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error computing category distribution: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()
