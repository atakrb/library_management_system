# Parametreli SQL sorguları ve işlem yönetimi

import sqlite3
from datetime import date, datetime, timedelta

from src.database import DatabaseError, _utf8_fold, get_connection

DAILY_FINE_RATE = 1.50
DEFAULT_LOAN_DAYS = 15
TIER_CODES = {
    "Student": 1,
    "Researcher": 2,
    "Faculty": 3,
    "Guest": 4,
}
STAFF_ROLE_CODES = {
    "Head Librarian": 5,
    "Circulation Officer": 6,
    "Cataloging Specialist": 7,
    "Archivist": 8,
}
VALID_TIERS = tuple(TIER_CODES.keys())
VALID_STAFF_ROLES = tuple(STAFF_ROLE_CODES.keys())
VALID_STATUSES = ("Active", "Suspended")
VALID_RESERVATION_STATUSES = ("Active", "Fulfilled", "Cancelled", "Expired")
VALID_FINE_STATUSES = ("Unpaid", "Paid", "Waived")


def _match_choice(value: str, allowed: tuple[str, ...]) -> str | None:
    # Girdiyi UTF-8 harf duyarsız eşleştirip standart değeri döndür
    folded = _utf8_fold(value.strip())
    for opt in allowed:
        if _utf8_fold(opt) == folded:
            return opt
    return None


def _format_integrity_error(err: sqlite3.IntegrityError) -> str:
    # Bütünlük hatasını okunabilir mesaja çevir
    msg = str(err)
    lower = msg.lower()
    if "foreign key constraint failed" in lower:
        return "Foreign key constraint violated: record is referenced by another table."
    if "unique constraint failed" in lower:
        return f"Duplicate record error: {msg}"
    if "check constraint failed" in lower:
        return f"Check constraint violated: {msg}"
    return f"Integrity error: {msg}"


def _fetch_all(query: str, params: tuple = ()) -> list[dict]:
    # Ortak parametreli SELECT çalıştırıcısı
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    except sqlite3.Error as err:
        raise DatabaseError(f"Query failed: {err}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


# --- SELECT SORGULARI (Task 5) ---

def get_dashboard_stats() -> dict:
    # Kullanıcı paneli için özet kütüphane istatistiklerini getir
    sql = """
        SELECT
            (SELECT COUNT(*) FROM books) AS total_titles,
            (SELECT COALESCE(SUM(available_copies), 0) FROM books) AS available_copies,
            (SELECT COALESCE(SUM(total_copies), 0) FROM books) AS total_copies,
            (SELECT COUNT(*) FROM members WHERE status = 'Active') AS active_members,
            (SELECT COUNT(*) FROM loans WHERE status IN ('Borrowed', 'Overdue')) AS active_loans,
            (SELECT COUNT(*) FROM loans WHERE status = 'Overdue') AS overdue_loans,
            (SELECT COALESCE(SUM(amount), 0) FROM fines WHERE status = 'Unpaid') AS unpaid_fines;
    """
    return _fetch_all(sql)[0]


def list_books() -> list[dict]:
    # Kitapları yazar ve kategoriyle listele
    sql = """
        SELECT
            b.book_id,
            b.isbn,
            b.title,
            a.first_name || ' ' || a.last_name AS author_name,
            c.category_name,
            b.publication_year,
            b.available_copies || '/' || b.total_copies AS stock
        FROM books b
        INNER JOIN authors a ON b.author_id = a.author_id
        INNER JOIN categories c ON b.category_id = c.category_id
        ORDER BY b.book_id;
    """
    return _fetch_all(sql)


def list_members() -> list[dict]:
    # Kayıtlı üyeleri listele
    sql = """
        SELECT
            member_id,
            first_name || ' ' || last_name AS full_name,
            email,
            membership_tier,
            status
        FROM members
        ORDER BY member_id;
    """
    return _fetch_all(sql)


def get_member_by_id(member_id: int) -> dict | None:
    # ID'ye göre tek üyenin detaylarını getir
    sql = """
        SELECT
            member_id,
            first_name,
            last_name,
            first_name || ' ' || last_name AS full_name,
            email,
            COALESCE(phone, '-') AS phone,
            membership_tier,
            membership_date,
            status
        FROM members
        WHERE member_id = ?;
    """
    rows = _fetch_all(sql, (member_id,))
    return rows[0] if rows else None


def list_loans() -> list[dict]:
    # Ödünç kayıtlarını ilişkili tablolarla listele
    sql = """
        SELECT
            l.loan_id,
            b.title AS book_title,
            m.first_name || ' ' || m.last_name AS member_name,
            s.first_name || ' ' || s.last_name AS staff_name,
            l.loan_date,
            l.due_date,
            COALESCE(l.return_date, '-') AS return_date,
            l.status
        FROM loans l
        INNER JOIN books b ON l.book_id = b.book_id
        INNER JOIN members m ON l.member_id = m.member_id
        INNER JOIN staff s ON l.staff_id = s.staff_id
        ORDER BY l.loan_id;
    """
    return _fetch_all(sql)


def list_reservations() -> list[dict]:
    # Rezervasyon kayıtlarını listele
    sql = """
        SELECT
            r.reservation_id,
            b.title AS book_title,
            m.first_name || ' ' || m.last_name AS member_name,
            r.reservation_date,
            r.expiry_date,
            r.status
        FROM reservations r
        INNER JOIN books b ON r.book_id = b.book_id
        INNER JOIN members m ON r.member_id = m.member_id
        ORDER BY r.reservation_id;
    """
    return _fetch_all(sql)


def list_fines() -> list[dict]:
    # Ceza kayıtlarını listele
    sql = """
        SELECT
            f.fine_id,
            f.loan_id,
            m.first_name || ' ' || m.last_name AS member_name,
            b.title AS book_title,
            f.amount,
            f.issued_date,
            f.status
        FROM fines f
        INNER JOIN loans l ON f.loan_id = l.loan_id
        INNER JOIN books b ON l.book_id = b.book_id
        INNER JOIN members m ON f.member_id = m.member_id
        ORDER BY f.fine_id;
    """
    return _fetch_all(sql)


# --- PARAMETRELİ ARAMA SORGUSU (Task 6) ---

def search_books(keyword: str) -> list[dict]:
    # Kullanıcı girdisiyle parametreli kitap araması yap
    cleaned = keyword.strip()
    if not cleaned:
        raise ValueError("Search keyword cannot be empty.")

    pattern = f"%{cleaned}%"
    sql = """
        SELECT
            b.book_id,
            b.isbn,
            b.title,
            a.first_name || ' ' || a.last_name AS author_name,
            c.category_name,
            b.available_copies || '/' || b.total_copies AS stock
        FROM books b
        INNER JOIN authors a ON b.author_id = a.author_id
        INNER JOIN categories c ON b.category_id = c.category_id
        WHERE b.title LIKE ?
           OR b.isbn LIKE ?
           OR (a.first_name || ' ' || a.last_name) LIKE ?
           OR c.category_name LIKE ?
        ORDER BY b.book_id;
    """
    return _fetch_all(sql, (pattern, pattern, pattern, pattern))


def search_members(keyword: str = "", tier: str = "All", status: str = "All") -> list[dict]:
    # Üyeleri ID, ad, e-posta, tür ve duruma göre parametreli ara
    conditions = []
    params = []

    cleaned = keyword.strip()
    if cleaned:
        pattern = f"%{cleaned}%"
        conditions.append(
            "(CAST(member_id AS TEXT) LIKE ? OR (first_name || ' ' || last_name) LIKE ? OR email LIKE ?)"
        )
        params.extend([pattern, pattern, pattern])

    if tier != "All":
        matched_tier = _match_choice(tier, VALID_TIERS)
        if not matched_tier:
            raise ValueError(f"Membership tier must be one of: {', '.join(VALID_TIERS)}.")
        conditions.append("membership_tier = ?")
        params.append(matched_tier)

    if status != "All":
        matched_status = _match_choice(status, VALID_STATUSES)
        if not matched_status:
            raise ValueError(f"Status must be one of: {', '.join(VALID_STATUSES)}.")
        conditions.append("status = ?")
        params.append(matched_status)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = f"""
        SELECT
            member_id,
            first_name || ' ' || last_name AS full_name,
            email,
            membership_tier,
            status
        FROM members
        {where_clause}
        ORDER BY member_id;
    """
    return _fetch_all(sql, tuple(params))


def search_loans(keyword: str = "", status: str = "All") -> list[dict]:
    # Ödünç kayıtlarını ID, kitap, üye, personel ve duruma göre parametreli ara
    valid_loan_statuses = ("Borrowed", "Overdue", "Returned")
    conditions = []
    params = []

    cleaned = keyword.strip()
    if cleaned:
        pattern = f"%{cleaned}%"
        conditions.append(
            "(CAST(l.loan_id AS TEXT) LIKE ? "
            "OR CAST(l.member_id AS TEXT) LIKE ? "
            "OR b.title LIKE ? "
            "OR (m.first_name || ' ' || m.last_name) LIKE ? "
            "OR (s.first_name || ' ' || s.last_name) LIKE ?)"
        )
        params.extend([pattern, pattern, pattern, pattern, pattern])

    if status != "All":
        matched_status = _match_choice(status, valid_loan_statuses)
        if not matched_status:
            raise ValueError(f"Loan status must be one of: {', '.join(valid_loan_statuses)}.")
        conditions.append("l.status = ?")
        params.append(matched_status)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = f"""
        SELECT
            l.loan_id,
            b.title AS book_title,
            m.first_name || ' ' || m.last_name AS member_name,
            s.first_name || ' ' || s.last_name AS staff_name,
            l.loan_date,
            l.due_date,
            COALESCE(l.return_date, '-') AS return_date,
            l.status
        FROM loans l
        INNER JOIN books b ON l.book_id = b.book_id
        INNER JOIN members m ON l.member_id = m.member_id
        INNER JOIN staff s ON l.staff_id = s.staff_id
        {where_clause}
        ORDER BY l.loan_id;
    """
    return _fetch_all(sql, tuple(params))


# --- VERİ DEĞİŞTİRME İŞLEMLERİ: INSERT, UPDATE, DELETE (Task 7 & 8) ---

def _generate_member_id(cursor: sqlite3.Cursor, tier: str, reg_date: date) -> int:
    # YYTNNN formatında üye ID üret (YY: yıl, T: üyelik kodu, NNN: sıra)
    prefix = (reg_date.year % 100) * 10 + TIER_CODES[tier]
    start_id = prefix * 1000 + 1
    end_id = prefix * 1000 + 999

    cursor.execute(
        "SELECT MAX(member_id) AS max_id FROM members WHERE member_id BETWEEN ? AND ?;",
        (start_id, end_id),
    )
    max_id = cursor.fetchone()["max_id"]
    new_id = start_id if max_id is None else int(max_id) + 1
    if new_id > end_id:
        raise ValueError(f"Yearly ID limit reached for {tier} ({reg_date.year}).")
    return new_id


def add_member(
    first_name: str,
    last_name: str,
    email: str,
    phone: str = "",
    tier: str = "Student",
) -> int:
    # Yeni üye ekle (YYTNNN özel ID ile INSERT)
    fname = first_name.strip()
    lname = last_name.strip()
    clean_email = email.strip().lower()
    clean_tier = _match_choice(tier or "Student", VALID_TIERS)

    if not fname or not lname or "@" not in clean_email:
        raise ValueError("Valid first name, last name, and email are required.")
    if not clean_tier:
        raise ValueError(f"Membership tier must be one of: {', '.join(VALID_TIERS)}.")

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        today = date.today()
        member_id = _generate_member_id(cursor, clean_tier, today)
        cursor.execute(
            """
            INSERT INTO members (member_id, first_name, last_name, email, phone, membership_tier, membership_date)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (member_id, fname, lname, clean_email, phone.strip() or None, clean_tier, today.isoformat()),
        )
        conn.commit()
        return member_id
    except sqlite3.IntegrityError as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(_format_integrity_error(err)) from err
    except sqlite3.Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Insert failed: {err}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def borrow_book(book_id: int, member_id: int, staff_id: int, custom_due_date: str = "") -> dict:
    # Kitap ödünç ver (INSERT + UPDATE tek işlemde; son iade isteğe bağlı veya +15 gün)
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # Üye durumunu denetle
        cursor.execute("SELECT first_name, last_name, status FROM members WHERE member_id = ?;", (member_id,))
        member = cursor.fetchone()
        if member is None:
            raise ValueError(f"Member ID {member_id} not found.")
        if member["status"] != "Active":
            raise ValueError("Suspended members cannot borrow books.")

        # Kitap stoğunu denetle
        cursor.execute("SELECT title, available_copies FROM books WHERE book_id = ?;", (book_id,))
        book = cursor.fetchone()
        if book is None:
            raise ValueError(f"Book ID {book_id} not found.")
        if book["available_copies"] <= 0:
            raise ValueError("No available copies left for this book.")

        # Personel kaydını denetle
        cursor.execute("SELECT staff_id FROM staff WHERE staff_id = ?;", (staff_id,))
        if cursor.fetchone() is None:
            raise ValueError(f"Staff ID {staff_id} not found.")

        today = date.today()
        cleaned_due = custom_due_date.strip()
        if cleaned_due:
            try:
                due = datetime.strptime(cleaned_due, "%Y-%m-%d").date()
            except ValueError as err:
                raise ValueError("Due date must be in YYYY-MM-DD format.") from err
            if due < today:
                raise ValueError("Due date cannot be earlier than the loan start date.")
        else:
            due = today + timedelta(days=DEFAULT_LOAN_DAYS)

        cursor.execute(
            """
            INSERT INTO loans (book_id, member_id, staff_id, loan_date, due_date, status)
            VALUES (?, ?, ?, ?, ?, 'Borrowed');
            """,
            (book_id, member_id, staff_id, today.isoformat(), due.isoformat()),
        )
        loan_id = int(cursor.lastrowid)

        cursor.execute(
            "UPDATE books SET available_copies = available_copies - 1 WHERE book_id = ?;",
            (book_id,),
        )
        conn.commit()
        return {
            "loan_id": loan_id,
            "book_title": book["title"],
            "member_name": f"{member['first_name']} {member['last_name']}",
            "loan_date": today.isoformat(),
            "due_date": due.isoformat(),
        }
    except sqlite3.IntegrityError as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(_format_integrity_error(err)) from err
    except sqlite3.Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Borrow transaction failed: {err}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def return_book(loan_id: int) -> dict:
    # Ödünç alınan kitabı iade et (UPDATE + gecikme cezası)
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT l.loan_id, l.book_id, l.member_id, l.due_date, l.status, b.title
            FROM loans l
            INNER JOIN books b ON l.book_id = b.book_id
            WHERE l.loan_id = ?;
            """,
            (loan_id,),
        )
        loan = cursor.fetchone()
        if loan is None:
            raise ValueError(f"Loan ID {loan_id} not found.")
        if loan["status"] == "Returned":
            raise ValueError(f"Loan ID {loan_id} is already returned.")

        today = date.today()
        due = datetime.strptime(loan["due_date"], "%Y-%m-%d").date()
        overdue_days = max(0, (today - due).days)
        fine_amount = round(overdue_days * DAILY_FINE_RATE, 2)

        # Ödünç durumunu ve kitap stoğunu güncelle
        cursor.execute(
            "UPDATE loans SET status = 'Returned', return_date = ? WHERE loan_id = ?;",
            (today.isoformat(), loan_id),
        )
        cursor.execute(
            "UPDATE books SET available_copies = available_copies + 1 WHERE book_id = ?;",
            (loan["book_id"],),
        )

        # Gecikme varsa ceza kaydı ekle veya güncelle
        if fine_amount > 0:
            cursor.execute("SELECT fine_id FROM fines WHERE loan_id = ?;", (loan_id,))
            existing_fine = cursor.fetchone()
            if existing_fine is None:
                cursor.execute(
                    """
                    INSERT INTO fines (loan_id, member_id, amount, issued_date, status)
                    VALUES (?, ?, ?, ?, 'Unpaid');
                    """,
                    (loan_id, loan["member_id"], fine_amount, today.isoformat()),
                )
            else:
                cursor.execute(
                    "UPDATE fines SET amount = ? WHERE loan_id = ?;",
                    (fine_amount, loan_id),
                )

        conn.commit()
        return {
            "loan_id": loan_id,
            "book_title": loan["title"],
            "return_date": today.isoformat(),
            "overdue_days": overdue_days,
            "fine_amount": fine_amount,
        }
    except sqlite3.IntegrityError as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(_format_integrity_error(err)) from err
    except sqlite3.Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Return transaction failed: {err}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def update_member(
    member_id: int,
    first_name: str = "",
    last_name: str = "",
    email: str = "",
    phone: str = "",
    membership_tier: str = "",
    status: str = "",
) -> dict | None:
    # Üyenin tüm bilgilerini güncelle; tür değişirse yeni YYTNNN ID üretip CASCADE ile taşı
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT member_id, first_name, last_name, email, phone, membership_tier, membership_date, status
            FROM members
            WHERE member_id = ?;
            """,
            (member_id,),
        )
        current = cursor.fetchone()
        if current is None:
            return None

        new_fname = first_name.strip() or current["first_name"]
        new_lname = last_name.strip() or current["last_name"]
        new_email = email.strip().lower() or current["email"]
        new_phone = phone.strip() if phone.strip() else current["phone"]
        new_tier = _match_choice(membership_tier, VALID_TIERS) if membership_tier.strip() else current["membership_tier"]
        new_status = _match_choice(status, VALID_STATUSES) if status.strip() else current["status"]

        if "@" not in new_email:
            raise ValueError("A valid email address is required.")
        if not new_tier:
            raise ValueError(f"Membership tier must be one of: {', '.join(VALID_TIERS)}.")
        if not new_status:
            raise ValueError(f"Status must be one of: {', '.join(VALID_STATUSES)}.")

        # Üyelik türü değiştiyse orijinal kayıt yılı + yeni türle yeni YYTNNN ID üret
        new_id = member_id
        if new_tier != current["membership_tier"]:
            reg_date = datetime.strptime(current["membership_date"], "%Y-%m-%d").date()
            new_id = _generate_member_id(cursor, new_tier, reg_date)

        # ON UPDATE CASCADE sayesinde loans, reservations ve fines otomatik güncellenir
        cursor.execute(
            """
            UPDATE members
            SET member_id = ?, first_name = ?, last_name = ?, email = ?, phone = ?, membership_tier = ?, status = ?
            WHERE member_id = ?;
            """,
            (new_id, new_fname, new_lname, new_email, new_phone, new_tier, new_status, member_id),
        )
        conn.commit()
        return {
            "old_member_id": member_id,
            "member_id": new_id,
            "id_changed": new_id != member_id,
            "full_name": f"{new_fname} {new_lname}",
            "email": new_email,
            "phone": new_phone or "-",
            "membership_tier": new_tier,
            "membership_date": current["membership_date"],
            "status": new_status,
        }
    except sqlite3.IntegrityError as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(_format_integrity_error(err)) from err
    except sqlite3.Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Member update failed: {err}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def update_member_status(member_id: int, new_status: str) -> bool:
    # Üye durumunu güncelle (UPDATE)
    clean_status = _match_choice(new_status, VALID_STATUSES)
    if not clean_status:
        raise ValueError(f"Status must be one of: {', '.join(VALID_STATUSES)}.")

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE members SET status = ? WHERE member_id = ?;",
            (clean_status, member_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    except sqlite3.IntegrityError as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(_format_integrity_error(err)) from err
    except sqlite3.Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Update failed: {err}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def delete_member(member_id: int) -> bool:
    # Üye kaydını sil (DELETE - yabancı anahtar korumalı)
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM members WHERE member_id = ?;", (member_id,))
        conn.commit()
        return cursor.rowcount > 0
    except sqlite3.IntegrityError as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(_format_integrity_error(err)) from err
    except sqlite3.Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Delete failed: {err}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


# --- PERSONEL (STAFF) YÖNETİMİ VE YYRNNN ID ALGORİTMASI ---

def get_manager_stats() -> dict:
    # Manager paneli için özet personel istatistiklerini getir
    sql = """
        SELECT
            (SELECT COUNT(*) FROM staff) AS total_staff,
            (SELECT COUNT(DISTINCT role) FROM staff) AS active_roles,
            (SELECT COUNT(*) FROM loans) AS total_loans_handled,
            (SELECT COUNT(*) FROM members) AS total_members;
    """
    return _fetch_all(sql)[0]


def search_staff(keyword: str = "", role: str = "All") -> list[dict]:
    # Personelleri ID, ad, e-posta ve role göre parametreli ara
    conditions = []
    params = []

    cleaned = keyword.strip()
    if cleaned:
        pattern = f"%{cleaned}%"
        conditions.append(
            "(CAST(staff_id AS TEXT) LIKE ? OR (first_name || ' ' || last_name) LIKE ? OR email LIKE ?)"
        )
        params.extend([pattern, pattern, pattern])

    if role != "All":
        matched_role = _match_choice(role, VALID_STAFF_ROLES)
        if not matched_role:
            raise ValueError(f"Staff role must be one of: {', '.join(VALID_STAFF_ROLES)}.")
        conditions.append("role = ?")
        params.append(matched_role)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = f"""
        SELECT
            staff_id,
            first_name,
            last_name,
            first_name || ' ' || last_name AS full_name,
            email,
            role,
            hire_date
        FROM staff
        {where_clause}
        ORDER BY staff_id;
    """
    return _fetch_all(sql, tuple(params))


def _generate_staff_id(cursor: sqlite3.Cursor, role: str, hire_date: date) -> int:
    # YYRNNN formatında personel ID üret (YY: yıl, R: 5-8 rol kodu, NNN: sıra)
    prefix = (hire_date.year % 100) * 10 + STAFF_ROLE_CODES[role]
    start_id = prefix * 1000 + 1
    end_id = prefix * 1000 + 999

    cursor.execute(
        "SELECT MAX(staff_id) AS max_id FROM staff WHERE staff_id BETWEEN ? AND ?;",
        (start_id, end_id),
    )
    max_id = cursor.fetchone()["max_id"]
    new_id = start_id if max_id is None else int(max_id) + 1
    if new_id > end_id:
        raise ValueError(f"Yearly ID limit reached for {role} ({hire_date.year}).")
    return new_id


def add_staff(first_name: str, last_name: str, email: str, role: str) -> int:
    # Yeni personel ekle (YYRNNN özel ID ile INSERT)
    fname = first_name.strip()
    lname = last_name.strip()
    clean_email = email.strip().lower()
    clean_role = _match_choice(role, VALID_STAFF_ROLES)

    if not fname or not lname or "@" not in clean_email:
        raise ValueError("Valid first name, last name, and email are required.")
    if not clean_role:
        raise ValueError(f"Staff role must be one of: {', '.join(VALID_STAFF_ROLES)}.")

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        today = date.today()
        staff_id = _generate_staff_id(cursor, clean_role, today)
        cursor.execute(
            """
            INSERT INTO staff (staff_id, first_name, last_name, email, role, hire_date)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (staff_id, fname, lname, clean_email, clean_role, today.isoformat()),
        )
        conn.commit()
        return staff_id
    except sqlite3.IntegrityError as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(_format_integrity_error(err)) from err
    except sqlite3.Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Staff insert failed: {err}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def update_staff(
    staff_id: int,
    first_name: str = "",
    last_name: str = "",
    email: str = "",
    role: str = "",
) -> dict | None:
    # Personel bilgilerini ve/veya rolünü güncelle (UPDATE)
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT staff_id, first_name, last_name, email, role FROM staff WHERE staff_id = ?;",
            (staff_id,),
        )
        current = cursor.fetchone()
        if current is None:
            return None

        new_fname = first_name.strip() or current["first_name"]
        new_lname = last_name.strip() or current["last_name"]
        new_email = email.strip().lower() or current["email"]
        new_role = _match_choice(role, VALID_STAFF_ROLES) if role.strip() else current["role"]

        if "@" not in new_email:
            raise ValueError("A valid email address is required.")
        if not new_role:
            raise ValueError(f"Staff role must be one of: {', '.join(VALID_STAFF_ROLES)}.")

        cursor.execute(
            """
            UPDATE staff
            SET first_name = ?, last_name = ?, email = ?, role = ?
            WHERE staff_id = ?;
            """,
            (new_fname, new_lname, new_email, new_role, staff_id),
        )
        conn.commit()
        return {
            "staff_id": staff_id,
            "full_name": f"{new_fname} {new_lname}",
            "email": new_email,
            "role": new_role,
        }
    except sqlite3.IntegrityError as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(_format_integrity_error(err)) from err
    except sqlite3.Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Staff update failed: {err}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def delete_staff(staff_id: int) -> bool:
    # Personel kaydını sil (DELETE - yabancı anahtar korumalı)
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM staff WHERE staff_id = ?;", (staff_id,))
        conn.commit()
        return cursor.rowcount > 0
    except sqlite3.IntegrityError as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(_format_integrity_error(err)) from err
    except sqlite3.Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Staff delete failed: {err}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


# --- REZERVASYON VE CEZA ARAMA, MANUEL VE OTOMATİK YÖNETİM ---

def search_reservations(keyword: str = "", status: str = "All") -> list[dict]:
    # Rezervasyonları ID, kitap, üye ve duruma göre parametreli ara
    conditions = []
    params = []

    cleaned = keyword.strip()
    if cleaned:
        pattern = f"%{cleaned}%"
        conditions.append(
            "(CAST(r.reservation_id AS TEXT) LIKE ? "
            "OR CAST(r.member_id AS TEXT) LIKE ? "
            "OR b.title LIKE ? "
            "OR (m.first_name || ' ' || m.last_name) LIKE ?)"
        )
        params.extend([pattern, pattern, pattern, pattern])

    if status != "All":
        matched_status = _match_choice(status, VALID_RESERVATION_STATUSES)
        if not matched_status:
            raise ValueError(f"Reservation status must be one of: {', '.join(VALID_RESERVATION_STATUSES)}.")
        conditions.append("r.status = ?")
        params.append(matched_status)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = f"""
        SELECT
            r.reservation_id,
            b.title AS book_title,
            m.first_name || ' ' || m.last_name AS member_name,
            r.reservation_date,
            r.expiry_date,
            r.status
        FROM reservations r
        INNER JOIN books b ON r.book_id = b.book_id
        INNER JOIN members m ON r.member_id = m.member_id
        {where_clause}
        ORDER BY r.reservation_id;
    """
    return _fetch_all(sql, tuple(params))


def search_fines(keyword: str = "", status: str = "All") -> list[dict]:
    # Cezaları ID, ödünç ID, üye, kitap ve duruma göre parametreli ara
    conditions = []
    params = []

    cleaned = keyword.strip()
    if cleaned:
        pattern = f"%{cleaned}%"
        conditions.append(
            "(CAST(f.fine_id AS TEXT) LIKE ? "
            "OR CAST(f.loan_id AS TEXT) LIKE ? "
            "OR CAST(f.member_id AS TEXT) LIKE ? "
            "OR b.title LIKE ? "
            "OR (m.first_name || ' ' || m.last_name) LIKE ?)"
        )
        params.extend([pattern, pattern, pattern, pattern, pattern])

    if status != "All":
        matched_status = _match_choice(status, VALID_FINE_STATUSES)
        if not matched_status:
            raise ValueError(f"Fine status must be one of: {', '.join(VALID_FINE_STATUSES)}.")
        conditions.append("f.status = ?")
        params.append(matched_status)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = f"""
        SELECT
            f.fine_id,
            f.loan_id,
            m.first_name || ' ' || m.last_name AS member_name,
            b.title AS book_title,
            f.amount,
            f.issued_date,
            COALESCE(f.paid_date, '-') AS paid_date,
            f.status
        FROM fines f
        INNER JOIN loans l ON f.loan_id = l.loan_id
        INNER JOIN books b ON l.book_id = b.book_id
        INNER JOIN members m ON f.member_id = m.member_id
        {where_clause}
        ORDER BY f.fine_id;
    """
    return _fetch_all(sql, tuple(params))


def update_reservation_manual(
    reservation_id: int,
    new_status: str = "",
    new_expiry_date: str = "",
) -> dict | None:
    # Rezervasyon durumunu ve/veya bitiş tarihini manuel güncelle (UPDATE)
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT reservation_id, reservation_date, expiry_date, status FROM reservations WHERE reservation_id = ?;",
            (reservation_id,),
        )
        current = cursor.fetchone()
        if current is None:
            return None

        status_val = _match_choice(new_status, VALID_RESERVATION_STATUSES) if new_status.strip() else current["status"]
        expiry_val = new_expiry_date.strip() or current["expiry_date"]

        if not status_val:
            raise ValueError(f"Reservation status must be one of: {', '.join(VALID_RESERVATION_STATUSES)}.")

        # Tarih biçimini doğrula (YYYY-MM-DD)
        try:
            datetime.strptime(expiry_val, "%Y-%m-%d")
        except ValueError as err:
            raise ValueError("Expiry date must be in YYYY-MM-DD format.") from err

        cursor.execute(
            "UPDATE reservations SET status = ?, expiry_date = ? WHERE reservation_id = ?;",
            (status_val, expiry_val, reservation_id),
        )
        conn.commit()
        return {
            "reservation_id": reservation_id,
            "status": status_val,
            "expiry_date": expiry_val,
        }
    except sqlite3.IntegrityError as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(_format_integrity_error(err)) from err
    except sqlite3.Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Reservation update failed: {err}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def update_fine_manual(
    fine_id: int,
    new_status: str = "",
    new_amount: str = "",
) -> dict | None:
    # Ceza durumunu ve/veya tutarını manuel güncelle (UPDATE)
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT fine_id, amount, issued_date, paid_date, status FROM fines WHERE fine_id = ?;",
            (fine_id,),
        )
        current = cursor.fetchone()
        if current is None:
            return None

        status_val = _match_choice(new_status, VALID_FINE_STATUSES) if new_status.strip() else current["status"]
        if not status_val:
            raise ValueError(f"Fine status must be one of: {', '.join(VALID_FINE_STATUSES)}.")

        if new_amount.strip():
            try:
                amount_val = round(float(new_amount.strip()), 2)
            except ValueError as err:
                raise ValueError("Amount must be a valid positive number.") from err
            if amount_val <= 0:
                raise ValueError("Amount must be greater than 0.")
        else:
            amount_val = float(current["amount"])

        # Ödeme tarihini duruma ve CHECK kısıtına uygun ayarla
        today_str = date.today().isoformat()
        if status_val == "Unpaid":
            paid_date_val = None
        else:
            paid_date_val = max(today_str, current["issued_date"])

        cursor.execute(
            "UPDATE fines SET status = ?, amount = ?, paid_date = ? WHERE fine_id = ?;",
            (status_val, amount_val, paid_date_val, fine_id),
        )
        conn.commit()
        return {
            "fine_id": fine_id,
            "status": status_val,
            "amount": amount_val,
            "paid_date": paid_date_val or "-",
        }
    except sqlite3.IntegrityError as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(_format_integrity_error(err)) from err
    except sqlite3.Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Fine update failed: {err}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


def auto_sync_reservations_and_fines() -> dict:
    # Süresi dolan rezervasyonları ve gecikmiş ödünç cezalarını otomatik güncelle
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        today = date.today()
        today_str = today.isoformat()

        # 1. Bitiş tarihi geçmiş aktif rezervasyonları Expired yap
        cursor.execute(
            "UPDATE reservations SET status = 'Expired' WHERE status = 'Active' AND expiry_date < ?;",
            (today_str,),
        )
        expired_reservations = cursor.rowcount

        # 2. Son teslim tarihi geçmiş Borrowed ödünçleri Overdue yap
        cursor.execute(
            "UPDATE loans SET status = 'Overdue' WHERE status = 'Borrowed' AND due_date < ?;",
            (today_str,),
        )
        overdue_marked = cursor.rowcount

        # 3. Gecikmiş ödünçler için cezaları otomatik hesapla / güncelle
        cursor.execute(
            "SELECT loan_id, member_id, due_date FROM loans WHERE status = 'Overdue' AND return_date IS NULL;"
        )
        overdue_loans = cursor.fetchall()
        fines_synced = 0
        for loan in overdue_loans:
            due = datetime.strptime(loan["due_date"], "%Y-%m-%d").date()
            overdue_days = max(1, (today - due).days)
            calc_amount = round(overdue_days * DAILY_FINE_RATE, 2)

            cursor.execute("SELECT fine_id, status, amount FROM fines WHERE loan_id = ?;", (loan["loan_id"],))
            existing = cursor.fetchone()
            if existing is None:
                cursor.execute(
                    """
                    INSERT INTO fines (loan_id, member_id, amount, issued_date, status)
                    VALUES (?, ?, ?, ?, 'Unpaid');
                    """,
                    (loan["loan_id"], loan["member_id"], calc_amount, today_str),
                )
                fines_synced += 1
            elif existing["status"] == "Unpaid" and abs(float(existing["amount"]) - calc_amount) > 0.001:
                cursor.execute(
                    "UPDATE fines SET amount = ? WHERE fine_id = ?;",
                    (calc_amount, existing["fine_id"]),
                )
                fines_synced += 1

        conn.commit()
        return {
            "expired_reservations": expired_reservations,
            "overdue_marked": overdue_marked,
            "fines_synced": fines_synced,
        }
    except sqlite3.Error as err:
        if conn is not None:
            conn.rollback()
        raise DatabaseError(f"Auto-sync failed: {err}") from err
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()
