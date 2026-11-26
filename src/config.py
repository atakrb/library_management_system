"""
Central configuration module for filesystem paths and library business constants.
Shared across both Part 1 (Rich CLI) and Part 2 (Desktop GUI).
"""

from pathlib import Path

# ============================================================================
# 1. FILESYSTEM PATHS
# ============================================================================

BASE_DIR: Path = Path(__file__).resolve().parent.parent
DB_PATH: Path = BASE_DIR / "library.db"

SQL_DIR: Path = BASE_DIR / "sql"
SCHEMA_SQL_PATH: Path = SQL_DIR / "01_schema.sql"
SAMPLE_DATA_SQL_PATH: Path = SQL_DIR / "02_sample_data.sql"

# ============================================================================
# 2. BUSINESS RULE CONSTANTS
# ============================================================================

# Daily late fee in USD charged per overdue day upon return
DAILY_FINE_RATE: float = 1.50

# Default loan duration in days by membership tier
DEFAULT_LOAN_DAYS: int = 14
TIER_LOAN_DAYS = {
    "Student": 14,
    "Researcher": 21,
    "Faculty": 30,
}

# Maximum concurrent active loans allowed per member by tier
MAX_ACTIVE_LOANS_DEFAULT: int = 3
TIER_MAX_ACTIVE_LOANS = {
    "Student": 3,
    "Researcher": 5,
    "Faculty": 8,
}

# Number of days a new book reservation remains active before expiring
RESERVATION_EXPIRY_DAYS: int = 14

# Maximum unpaid fine threshold (USD) before borrowing is blocked
MAX_UNPAID_FINE_THRESHOLD: float = 25.00

# Allowed domain values matching SQLite CHECK constraints
VALID_MEMBER_TIERS = ("Student", "Faculty", "Researcher")
VALID_MEMBER_STATUSES = ("Active", "Suspended")
VALID_STAFF_ROLES = ("Head Librarian", "Circulation Officer", "Cataloging Specialist", "Archivist")
VALID_LOAN_STATUSES = ("Borrowed", "Returned", "Overdue")
VALID_RESERVATION_STATUSES = ("Active", "Fulfilled", "Cancelled", "Expired")
VALID_FINE_STATUSES = ("Unpaid", "Paid", "Waived")
