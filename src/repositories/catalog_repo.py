"""
Catalog Repository (books, authors, categories).
Contains strictly parameterized SQL queries with try/except/finally blocks.
Never prints or prompts; returns structured dictionaries or raises domain exceptions.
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
# 1. BOOKS QUERIES & CRUD
# ============================================================================

def get_all_books() -> List[Dict[str, Any]]:
    """Retrieve all books joined with their author, category, and active reservation counts."""
    conn = None
    cursor = None
    query = """
        SELECT
            b.book_id,
            b.isbn,
            b.title,
            b.author_id,
            (a.first_name || ' ' || a.last_name) AS author_name,
            b.category_id,
            c.category_name,
            b.publisher,
            b.publication_year,
            b.shelf_location,
            b.total_copies,
            b.available_copies,
            (
                SELECT COUNT(*)
                FROM reservations r
                WHERE r.book_id = b.book_id AND r.status = 'Active'
            ) AS active_reservations
        FROM books b
        INNER JOIN authors a    ON b.author_id = a.author_id
        INNER JOIN categories c ON b.category_id = c.category_id
        ORDER BY b.book_id ASC;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query)
        return _rows_to_dicts(cursor.fetchall())
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error fetching books catalog: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def get_book_by_id(book_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve a single book by its primary key joined with author and category info."""
    conn = None
    cursor = None
    query = """
        SELECT
            b.book_id,
            b.isbn,
            b.title,
            b.author_id,
            (a.first_name || ' ' || a.last_name) AS author_name,
            b.category_id,
            c.category_name,
            b.publisher,
            b.publication_year,
            b.shelf_location,
            b.total_copies,
            b.available_copies
        FROM books b
        INNER JOIN authors a    ON b.author_id = a.author_id
        INNER JOIN categories c ON b.category_id = c.category_id
        WHERE b.book_id = ?;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (book_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error fetching book #{book_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def search_books(keyword: str) -> List[Dict[str, Any]]:
    """
    Parameterized search across book title, author full name, ISBN, category, or publisher.
    """
    conn = None
    cursor = None
    pattern = f"%{keyword.strip()}%"
    query = """
        SELECT
            b.book_id,
            b.isbn,
            b.title,
            (a.first_name || ' ' || a.last_name) AS author_name,
            c.category_name,
            b.publisher,
            b.publication_year,
            b.shelf_location,
            b.total_copies,
            b.available_copies
        FROM books b
        INNER JOIN authors a    ON b.author_id = a.author_id
        INNER JOIN categories c ON b.category_id = c.category_id
        WHERE b.title LIKE ?
           OR (a.first_name || ' ' || a.last_name) LIKE ?
           OR b.isbn LIKE ?
           OR c.category_name LIKE ?
           OR b.publisher LIKE ?
        ORDER BY b.title ASC;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (pattern, pattern, pattern, pattern, pattern))
        return _rows_to_dicts(cursor.fetchall())
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error searching books: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def add_book(
    isbn: str,
    title: str,
    author_id: int,
    category_id: int,
    publisher: str,
    publication_year: int,
    shelf_location: str,
    total_copies: int,
) -> int:
    """Insert a new book into the catalog and return its new book_id."""
    conn = None
    cursor = None
    query = """
        INSERT INTO books (
            isbn, title, author_id, category_id, publisher,
            publication_year, shelf_location, total_copies, available_copies
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            query,
            (
                isbn,
                title,
                author_id,
                category_id,
                publisher,
                publication_year,
                shelf_location,
                total_copies,
                total_copies,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)
    except sqlite3.IntegrityError as exc:
        if conn is not None:
            conn.rollback()
        err_msg = str(exc).lower()
        if "unique" in err_msg:
            raise DuplicateRecordError(f"A book with ISBN '{isbn}' already exists.") from exc
        if "foreign key" in err_msg:
            raise ForeignKeyConstraintError(
                f"Invalid author_id (#{author_id}) or category_id (#{category_id})."
            ) from exc
        raise DatabaseOperationError(f"Integrity constraint violation while adding book: {exc}") from exc
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(f"Database error while adding book: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def update_book_inventory(book_id: int, new_total_copies: int, new_available_copies: int) -> None:
    """Update a book's total_copies and available_copies using a parameterized UPDATE query."""
    conn = None
    cursor = None
    query = """
        UPDATE books
        SET total_copies = ?,
            available_copies = ?
        WHERE book_id = ?;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (new_total_copies, new_available_copies, book_id))
        if cursor.rowcount == 0:
            conn.rollback()
            raise NotFoundError(f"Book ID #{book_id} was not found.")
        conn.commit()
    except sqlite3.IntegrityError as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(
            f"CHECK constraint violation updating book #{book_id} copies: {exc}"
        ) from exc
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(f"Error updating book #{book_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def delete_book(book_id: int) -> None:
    """Delete a book by ID. Raises ForeignKeyConstraintError if linked loans exist."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM books WHERE book_id = ?;", (book_id,))
        if cursor.rowcount == 0:
            conn.rollback()
            raise NotFoundError(f"Book ID #{book_id} does not exist.")
        conn.commit()
    except sqlite3.IntegrityError as exc:
        if conn is not None:
            conn.rollback()
        raise ForeignKeyConstraintError(
            f"Cannot delete Book ID #{book_id} because it has linked loan records (ON DELETE RESTRICT)."
        ) from exc
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(f"Error deleting book #{book_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


# ============================================================================
# 2. AUTHORS & CATEGORIES QUERIES & CRUD
# ============================================================================

def get_all_authors() -> List[Dict[str, Any]]:
    """Retrieve all authors along with their published book count in the catalog."""
    conn = None
    cursor = None
    query = """
        SELECT
            a.author_id,
            a.first_name,
            a.last_name,
            (a.first_name || ' ' || a.last_name) AS full_name,
            COALESCE(a.nationality, 'Unknown') AS nationality,
            a.birth_year,
            COUNT(b.book_id) AS book_count
        FROM authors a
        LEFT JOIN books b ON a.author_id = b.author_id
        GROUP BY a.author_id
        ORDER BY a.author_id ASC;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query)
        return _rows_to_dicts(cursor.fetchall())
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error fetching authors: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def add_author(
    first_name: str,
    last_name: str,
    nationality: Optional[str] = None,
    birth_year: Optional[int] = None,
) -> int:
    """Insert a new author using a parameterized INSERT statement."""
    conn = None
    cursor = None
    query = """
        INSERT INTO authors (first_name, last_name, nationality, birth_year)
        VALUES (?, ?, ?, ?);
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (first_name, last_name, nationality, birth_year))
        conn.commit()
        return int(cursor.lastrowid)
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(f"Error adding author: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def get_all_categories() -> List[Dict[str, Any]]:
    """Retrieve all book categories with their total book titles and copy counts."""
    conn = None
    cursor = None
    query = """
        SELECT
            c.category_id,
            c.category_name,
            COALESCE(c.description, '') AS description,
            COUNT(b.book_id) AS book_count,
            COALESCE(SUM(b.total_copies), 0) AS total_copies
        FROM categories c
        LEFT JOIN books b ON c.category_id = b.category_id
        GROUP BY c.category_id
        ORDER BY c.category_id ASC;
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query)
        return _rows_to_dicts(cursor.fetchall())
    except sqlite3.Error as exc:
        raise DatabaseOperationError(f"Error fetching categories: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def add_category(category_name: str, description: Optional[str] = None) -> int:
    """Insert a new category using a parameterized INSERT query."""
    conn = None
    cursor = None
    query = """
        INSERT INTO categories (category_name, description)
        VALUES (?, ?);
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, (category_name, description))
        conn.commit()
        return int(cursor.lastrowid)
    except sqlite3.IntegrityError as exc:
        if conn is not None:
            conn.rollback()
        raise DuplicateRecordError(f"Category '{category_name}' already exists.") from exc
    except sqlite3.Error as exc:
        if conn is not None:
            conn.rollback()
        raise DatabaseOperationError(f"Error adding category: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()
