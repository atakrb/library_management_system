"""
Library Business Service Layer (library_service.py).
Coordinates repositories, validates domain inputs, enforces library business rules,
and returns structured dictionaries/lists or raises custom domain exceptions.
Zero print() or input() calls — 100% ready for Part 2 Desktop GUI (Tkinter / PyQt).
"""

import re
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from src.config import (
    DAILY_FINE_RATE,
    DEFAULT_LOAN_DAYS,
    MAX_ACTIVE_LOANS_DEFAULT,
    MAX_UNPAID_FINE_THRESHOLD,
    RESERVATION_EXPIRY_DAYS,
    TIER_LOAN_DAYS,
    TIER_MAX_ACTIVE_LOANS,
    VALID_MEMBER_STATUSES,
    VALID_MEMBER_TIERS,
)
from src.database import initialize_database
from src.exceptions import (
    BusinessRuleError,
    NotFoundError,
    ValidationError,
)
from src.repositories import catalog_repo, circulation_repo, people_repo

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ============================================================================
# 1. SYSTEM & DATABASE MANAGEMENT
# ============================================================================

def init_or_reset_system(force_reset: bool = False) -> Dict[str, Any]:
    """Initialize or reset the SQLite database to the 8-table schema and seed data."""
    return initialize_database(force_reset=force_reset)


# ============================================================================
# 2. CATALOG MANAGEMENT (BOOKS, AUTHORS, CATEGORIES)
# ============================================================================

def list_all_books() -> List[Dict[str, Any]]:
    """Return all books with joined author, category, and active reservation counts."""
    return catalog_repo.get_all_books()


def search_catalog(keyword: str) -> List[Dict[str, Any]]:
    """Validate search keyword and execute parameterized catalog search."""
    cleaned = keyword.strip()
    if not cleaned:
        raise ValidationError("Search keyword cannot be empty.")
    return catalog_repo.search_books(cleaned)


def list_all_authors() -> List[Dict[str, Any]]:
    """Return all authors with their book counts."""
    return catalog_repo.get_all_authors()


def create_author(
    first_name: str,
    last_name: str,
    nationality: Optional[str] = None,
    birth_year: Optional[int] = None,
) -> Dict[str, Any]:
    """Validate and register a new author."""
    fname = first_name.strip()
    lname = last_name.strip()
    if not fname or not lname:
        raise ValidationError("Author first name and last name are required.")

    if birth_year is not None and not (1000 <= birth_year <= 2100):
        raise ValidationError("Author birth year must be between 1000 and 2100.")

    clean_nat = nationality.strip() if nationality and nationality.strip() else "Unknown"
    author_id = catalog_repo.add_author(fname, lname, clean_nat, birth_year)
    return {
        "author_id": author_id,
        "full_name": f"{fname} {lname}",
        "nationality": clean_nat,
        "birth_year": birth_year,
    }


def list_all_categories() -> List[Dict[str, Any]]:
    """Return all categories with book and copy counts."""
    return catalog_repo.get_all_categories()


def create_category(category_name: str, description: Optional[str] = None) -> Dict[str, Any]:
    """Validate and add a new book category."""
    name = category_name.strip()
    if not name:
        raise ValidationError("Category name cannot be empty.")
    desc = description.strip() if description and description.strip() else ""
    cat_id = catalog_repo.add_category(name, desc)
    return {
        "category_id": cat_id,
        "category_name": name,
        "description": desc,
    }


def create_book(
    isbn: str,
    title: str,
    author_id: int,
    category_id: int,
    publisher: str,
    publication_year: int,
    shelf_location: str,
    total_copies: int,
) -> Dict[str, Any]:
    """Validate domain constraints and add a new book to the catalog."""
    clean_isbn = isbn.strip()
    clean_title = title.strip()
    clean_publisher = publisher.strip() or "Academic Press"
    clean_shelf = shelf_location.strip().upper() or "GEN-01"

    if not clean_isbn or len(clean_isbn) < 5:
        raise ValidationError("A valid ISBN (at least 5 characters) is required.")
    if not clean_title:
        raise ValidationError("Book title cannot be empty.")
    if not (1450 <= publication_year <= 2100):
        raise ValidationError("Publication year must be between 1450 and 2100.")
    if total_copies < 1:
        raise ValidationError("Total copies must be at least 1.")

    new_book_id = catalog_repo.add_book(
        isbn=clean_isbn,
        title=clean_title,
        author_id=author_id,
        category_id=category_id,
        publisher=clean_publisher,
        publication_year=publication_year,
        shelf_location=clean_shelf,
        total_copies=total_copies,
    )
    book = catalog_repo.get_book_by_id(new_book_id)
    return book or {"book_id": new_book_id, "title": clean_title}


def adjust_book_copies(book_id: int, new_total_copies: int) -> Dict[str, Any]:
    """
    Safely adjust a book's total_copies while preserving accurate available_copies
    based on currently borrowed copies.
    """
    if new_total_copies < 1:
        raise ValidationError("Total copies must be at least 1.")

    book = catalog_repo.get_book_by_id(book_id)
    if not book:
        raise NotFoundError(f"Book ID #{book_id} was not found.")

    currently_borrowed = book["total_copies"] - book["available_copies"]
    if new_total_copies < currently_borrowed:
        raise BusinessRuleError(
            f"Cannot reduce total copies of '{book['title']}' to {new_total_copies} "
            f"because {currently_borrowed} copy/copies are currently checked out."
        )

    new_available = new_total_copies - currently_borrowed
    catalog_repo.update_book_inventory(book_id, new_total_copies, new_available)
    updated_book = catalog_repo.get_book_by_id(book_id)
    return updated_book or {}


def remove_book(book_id: int) -> Dict[str, Any]:
    """Delete a book by ID (triggers FK RESTRICT error if loan history exists)."""
    book = catalog_repo.get_book_by_id(book_id)
    if not book:
        raise NotFoundError(f"Book ID #{book_id} does not exist.")
    catalog_repo.delete_book(book_id)
    return book


# ============================================================================
# 3. MEMBER & STAFF MANAGEMENT
# ============================================================================

def list_all_members() -> List[Dict[str, Any]]:
    """Return all registered members with active loan counts and unpaid fine totals."""
    return people_repo.get_all_members()


def search_members(keyword: str) -> List[Dict[str, Any]]:
    """Parameterized search for members."""
    cleaned = keyword.strip()
    if not cleaned:
        raise ValidationError("Search keyword cannot be empty.")
    return people_repo.search_members(cleaned)


def register_member(
    first_name: str,
    last_name: str,
    email: str,
    phone: Optional[str] = None,
    membership_tier: str = "Student",
) -> Dict[str, Any]:
    """Validate and register a new library member."""
    fname = first_name.strip()
    lname = last_name.strip()
    clean_email = email.strip().lower()
    clean_phone = phone.strip() if phone and phone.strip() else None
    clean_tier = membership_tier.strip().title()

    if not fname or not lname:
        raise ValidationError("Member first name and last name are required.")
    if not EMAIL_REGEX.match(clean_email):
        raise ValidationError(f"Invalid email address format: '{email}'.")
    if clean_tier not in VALID_MEMBER_TIERS:
        raise ValidationError(
            f"Invalid membership tier '{membership_tier}'. Must be one of {VALID_MEMBER_TIERS}."
        )

    new_id = people_repo.add_member(
        first_name=fname,
        last_name=lname,
        email=clean_email,
        phone=clean_phone,
        membership_tier=clean_tier,
        status="Active",
    )
    member = people_repo.get_member_by_id(new_id)
    return member or {"member_id": new_id, "full_name": f"{fname} {lname}"}


def change_member_status(member_id: int, new_status: str) -> Dict[str, Any]:
    """Activate or suspend a library member."""
    clean_status = new_status.strip().title()
    if clean_status not in VALID_MEMBER_STATUSES:
        raise ValidationError(f"Status must be one of {VALID_MEMBER_STATUSES}.")

    member = people_repo.get_member_by_id(member_id)
    if not member:
        raise NotFoundError(f"Member ID #{member_id} does not exist.")

    people_repo.update_member_status(member_id, clean_status)
    updated = people_repo.get_member_by_id(member_id)
    return updated or {}


def remove_member(member_id: int) -> Dict[str, Any]:
    """
    Delete a member by ID.
    Demonstrates SQLite FOREIGN KEY ON DELETE RESTRICT enforcement when the member
    has existing loans, reservations, or fines.
    """
    member = people_repo.get_member_by_id(member_id)
    if not member:
        raise NotFoundError(f"Member ID #{member_id} does not exist.")
    people_repo.delete_member(member_id)
    return member


def list_all_staff() -> List[Dict[str, Any]]:
    """Return all library staff members with their processed loan counts."""
    return people_repo.get_all_staff()


# ============================================================================
# 4. CIRCULATION WORKFLOWS (ISSUE LOAN, RETURN BOOK, RESERVATIONS, FINES)
# ============================================================================

def list_loans(active_only: bool = True) -> List[Dict[str, Any]]:
    """Return active loans ('Borrowed'/'Overdue') or full loan history."""
    return circulation_repo.get_loans(active_only=active_only)


def borrow_book(book_id: int, member_id: int, staff_id: int) -> Dict[str, Any]:
    """
    Issue a new book loan after enforcing all library business policies:
    1. Member, Book, and Staff must exist.
    2. Member status must be 'Active' (not 'Suspended').
    3. Member unpaid fines must not exceed MAX_UNPAID_FINE_THRESHOLD.
    4. Member active loans must be below their tier limit (Student=3, Researcher=5, Faculty=8).
    5. Member cannot already have an active unreturned loan for the same book.
    6. Book must have available_copies > 0.
    """
    member = people_repo.get_member_by_id(member_id)
    if not member:
        raise NotFoundError(f"Member ID #{member_id} does not exist.")

    book = catalog_repo.get_book_by_id(book_id)
    if not book:
        raise NotFoundError(f"Book ID #{book_id} does not exist.")

    staff = people_repo.get_staff_by_id(staff_id)
    if not staff:
        raise NotFoundError(f"Staff ID #{staff_id} does not exist.")

    if member["status"] != "Active":
        raise BusinessRuleError(
            f"Member '{member['full_name']}' is currently '{member['status']}' and cannot borrow books."
        )

    if member["unpaid_fines"] >= MAX_UNPAID_FINE_THRESHOLD:
        raise BusinessRuleError(
            f"Member '{member['full_name']}' has ${member['unpaid_fines']:.2f} in unpaid fines "
            f"(limit is ${MAX_UNPAID_FINE_THRESHOLD:.2f}). Please settle fines first."
        )

    tier = member["membership_tier"]
    max_allowed = TIER_MAX_ACTIVE_LOANS.get(tier, MAX_ACTIVE_LOANS_DEFAULT)
    if member["active_loans"] >= max_allowed:
        raise BusinessRuleError(
            f"Member '{member['full_name']}' ({tier}) already has {member['active_loans']} active loans "
            f"(maximum allowed for {tier} tier is {max_allowed})."
        )

    if circulation_repo.has_active_loan_for_book(member_id, book_id):
        raise BusinessRuleError(
            f"Member '{member['full_name']}' already has an active copy of '{book['title']}' checked out."
        )

    if book["available_copies"] <= 0:
        raise BusinessRuleError(
            f"'{book['title']}' currently has 0 available copies. Consider placing a Reservation instead."
        )

    loan_days = TIER_LOAN_DAYS.get(tier, DEFAULT_LOAN_DAYS)
    today = date.today()
    due_date = today + timedelta(days=loan_days)

    loan_id = circulation_repo.create_loan_transaction(
        book_id=book_id,
        member_id=member_id,
        staff_id=staff_id,
        loan_date=today.isoformat(),
        due_date=due_date.isoformat(),
    )

    return {
        "loan_id": loan_id,
        "book_id": book_id,
        "book_title": book["title"],
        "member_id": member_id,
        "member_name": member["full_name"],
        "membership_tier": tier,
        "staff_name": staff["full_name"],
        "loan_date": today.isoformat(),
        "due_date": due_date.isoformat(),
        "loan_days": loan_days,
    }


def return_borrowed_book(loan_id: int, return_date_override: Optional[str] = None) -> Dict[str, Any]:
    """
    Process a book return in an atomic transaction:
    - Marks the loan as 'Returned'
    - Increments the book's available_copies by 1
    - Automatically calculates late days and generates/updates an 'Unpaid' fine
      at DAILY_FINE_RATE ($1.50/day) if returned past due_date.
    """
    loan = circulation_repo.get_loan_by_id(loan_id)
    if not loan:
        raise NotFoundError(f"Loan ID #{loan_id} was not found.")

    if loan["status"] == "Returned":
        raise BusinessRuleError(
            f"Loan ID #{loan_id} ('{loan['book_title']}') was already returned on {loan['return_date']}."
        )

    loan_date_obj = datetime.strptime(loan["loan_date"], "%Y-%m-%d").date()
    due_date_obj = datetime.strptime(loan["due_date"], "%Y-%m-%d").date()

    if return_date_override:
        try:
            return_date_obj = datetime.strptime(return_date_override.strip(), "%Y-%m-%d").date()
        except ValueError as exc:
            raise ValidationError("Return date must be in YYYY-MM-DD format.") from exc
    else:
        return_date_obj = date.today()

    # Satisfy SQLite CHECK (return_date >= loan_date)
    if return_date_obj < loan_date_obj:
        return_date_obj = loan_date_obj

    overdue_days = max(0, (return_date_obj - due_date_obj).days)
    fine_amount = round(overdue_days * DAILY_FINE_RATE, 2) if overdue_days > 0 else 0.0

    fine_id = circulation_repo.complete_return_transaction(
        loan_id=loan_id,
        book_id=loan["book_id"],
        member_id=loan["member_id"],
        return_date=return_date_obj.isoformat(),
        fine_amount=fine_amount,
    )

    return {
        "loan_id": loan_id,
        "book_title": loan["book_title"],
        "member_name": loan["member_name"],
        "loan_date": loan["loan_date"],
        "due_date": loan["due_date"],
        "return_date": return_date_obj.isoformat(),
        "overdue_days": overdue_days,
        "fine_amount": fine_amount,
        "fine_id": fine_id,
    }


def list_reservations(active_only: bool = False) -> List[Dict[str, Any]]:
    """Return book reservations (all or active only)."""
    return circulation_repo.get_all_reservations(active_only=active_only)


def reserve_book(book_id: int, member_id: int) -> Dict[str, Any]:
    """
    Place an active reservation on a book for a member.
    Validates member active status and ensures no duplicate active reservation or loan exists.
    """
    member = people_repo.get_member_by_id(member_id)
    if not member:
        raise NotFoundError(f"Member ID #{member_id} does not exist.")
    if member["status"] != "Active":
        raise BusinessRuleError(
            f"Suspended member '{member['full_name']}' cannot place book reservations."
        )

    book = catalog_repo.get_book_by_id(book_id)
    if not book:
        raise NotFoundError(f"Book ID #{book_id} does not exist.")

    if circulation_repo.has_active_loan_for_book(member_id, book_id):
        raise BusinessRuleError(
            f"Member '{member['full_name']}' already has '{book['title']}' checked out."
        )

    if circulation_repo.has_active_reservation(member_id, book_id):
        raise BusinessRuleError(
            f"Member '{member['full_name']}' already has an active reservation for '{book['title']}'."
        )

    today = date.today()
    expiry = today + timedelta(days=RESERVATION_EXPIRY_DAYS)
    reservation_id = circulation_repo.add_reservation(
        book_id=book_id,
        member_id=member_id,
        reservation_date=today.isoformat(),
        expiry_date=expiry.isoformat(),
    )
    return {
        "reservation_id": reservation_id,
        "book_title": book["title"],
        "member_name": member["full_name"],
        "reservation_date": today.isoformat(),
        "expiry_date": expiry.isoformat(),
        "status": "Active",
    }


def cancel_reservation(reservation_id: int) -> Dict[str, Any]:
    """Cancel an active reservation."""
    circulation_repo.update_reservation_status(reservation_id, "Cancelled")
    return {"reservation_id": reservation_id, "status": "Cancelled"}


def list_fines(unpaid_only: bool = False) -> List[Dict[str, Any]]:
    """Return all fines or only unpaid fines."""
    return circulation_repo.get_all_fines(unpaid_only=unpaid_only)


def pay_or_waive_fine(fine_id: int, action: str = "Paid") -> Dict[str, Any]:
    """Settle an unpaid fine as 'Paid' or 'Waived'."""
    clean_action = action.strip().title()
    if clean_action not in ("Paid", "Waived"):
        raise ValidationError("Fine settlement action must be 'Paid' or 'Waived'.")

    fine = circulation_repo.get_fine_by_id(fine_id)
    if not fine:
        raise NotFoundError(f"Fine ID #{fine_id} does not exist.")

    if fine["status"] != "Unpaid":
        raise BusinessRuleError(
            f"Fine ID #{fine_id} is already marked as '{fine['status']}'."
        )

    issued_date_obj = datetime.strptime(fine["issued_date"], "%Y-%m-%d").date()
    paid_date_obj = max(date.today(), issued_date_obj)

    circulation_repo.settle_fine(fine_id, clean_action, paid_date_obj.isoformat())
    return {
        "fine_id": fine_id,
        "member_name": fine["member_name"],
        "book_title": fine["book_title"],
        "amount": fine["amount"],
        "status": clean_action,
        "paid_date": paid_date_obj.isoformat(),
    }


# ============================================================================
# 5. ANALYTICS & DASHBOARD SUMMARY
# ============================================================================

def get_analytics_report() -> Dict[str, Any]:
    """Gather comprehensive KPIs, top borrowed books, and category breakdown."""
    return {
        "kpis": circulation_repo.get_dashboard_KPIs(),
        "top_books": circulation_repo.get_top_borrowed_books(limit=5),
        "categories": circulation_repo.get_category_distribution(),
    }
