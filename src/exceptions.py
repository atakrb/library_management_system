"""
Custom domain exception hierarchy for the Library Management System.
Enables clean separation between backend repositories/services and any UI layer
(Rich CLI in Part 1 or Tkinter/PyQt GUI in Part 2).
"""


class LibraryError(Exception):
    """Base exception for all Library Management System errors."""


class ValidationError(LibraryError):
    """Raised when user or caller input fails domain validation rules."""


class NotFoundError(LibraryError):
    """Raised when a requested entity (Book, Member, Loan, etc.) does not exist."""


class DuplicateRecordError(LibraryError):
    """Raised when a UNIQUE constraint is violated (e.g., duplicate ISBN or Email)."""


class ForeignKeyConstraintError(LibraryError):
    """Raised when a Foreign Key constraint (such as ON DELETE RESTRICT) prevents an action."""


class BusinessRuleError(LibraryError):
    """
    Raised when an operation violates a library policy
    (e.g., suspended member, max loan limit reached, no available copies).
    """


class DatabaseOperationError(LibraryError):
    """Raised when an unexpected low-level SQLite error occurs."""
