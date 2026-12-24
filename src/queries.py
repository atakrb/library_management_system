# Parametreli SQL sorguları ve işlem yönetimi

import sqlite3
from datetime import date, datetime, timedelta

from src.database import _utf8_fold, get_cursor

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


def _fetch_all(query: str, params: tuple = ()) -> list[dict]:
    # Ortak parametreli SELECT çalıştırıcısı
    with get_cursor() as cursor:
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]


# --- SELECT ve Listeleme Sorguları ---

def get_dashboard_stats() -> dict:
    # Genel bakış ekranı için özet kütüphane istatistiklerini getir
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


def list_authors() -> list[dict]:
    # Yazarları soyad ve ada göre sıralı listele
    sql = """
        SELECT
            author_id,
            first_name,
            last_name,
            first_name || ' ' || last_name AS full_name,
            COALESCE(nationality, '-') AS nationality,
            birth_year
        FROM authors
        ORDER BY last_name, first_name;
    """
    return _fetch_all(sql)


def add_author(
    first_name: str,
    last_name: str,
    nationality: str = "",
    birth_year: str | int | None = None,
) -> int:
    # Yeni yazar kaydı ekle ve oluşan ID'yi döndür
    fname = first_name.strip()
    lname = last_name.strip()
    if not fname or not lname:
        raise ValueError("Author first name and last name are required.")

    byear: int | None = None
    if birth_year is not None and str(birth_year).strip() != "":
        try:
            byear = int(str(birth_year).strip())
        except ValueError as err:
            raise ValueError("Birth year must be an integer between 1000 and 2100.") from err
        if byear < 1000 or byear > 2100:
            raise ValueError("Birth year must be between 1000 and 2100.")

    with get_cursor(commit=True) as cursor:
        cursor.execute(
            """
            INSERT INTO authors (first_name, last_name, nationality, birth_year)
            VALUES (?, ?, ?, ?);
            """,
            (fname, lname, nationality.strip() or None, byear),
        )
        return int(cursor.lastrowid)


def list_categories() -> list[dict]:
    # Kategorileri alfabetik olarak listele
    sql = """
        SELECT
            category_id,
            category_name,
            COALESCE(description, '-') AS description
        FROM categories
        ORDER BY category_name;
    """
    return _fetch_all(sql)


def add_category(category_name: str, description: str = "") -> int:
    # Yeni kategori kaydı ekle ve oluşan ID'yi döndür
    cname = category_name.strip()
    if not cname:
        raise ValueError("Category name cannot be empty.")

    with get_cursor(commit=True) as cursor:
        cursor.execute(
            "INSERT INTO categories (category_name, description) VALUES (?, ?);",
            (cname, description.strip() or None),
        )
        return int(cursor.lastrowid)


def list_books() -> list[dict]:
    # Kitapları yazar ve kategori bilgileriyle listele
    sql = """
        SELECT
            b.book_id,
            b.isbn,
            b.title,
            b.author_id,
            a.first_name || ' ' || a.last_name AS author_name,
            b.category_id,
            c.category_name,
            b.publisher,
            b.publication_year,
            b.shelf_location,
            b.total_copies,
            b.available_copies,
            b.available_copies || '/' || b.total_copies AS stock
        FROM books b
        INNER JOIN authors a ON b.author_id = a.author_id
        INNER JOIN categories c ON b.category_id = c.category_id
        ORDER BY b.book_id;
    """
    return _fetch_all(sql)


def get_book_by_id(book_id: int) -> dict | None:
    # ID'ye göre tek kitabın detaylarını getir
    sql = """
        SELECT
            b.book_id,
            b.isbn,
            b.title,
            b.author_id,
            a.first_name || ' ' || a.last_name AS author_name,
            b.category_id,
            c.category_name,
            b.publisher,
            b.publication_year,
            b.shelf_location,
            b.total_copies,
            b.available_copies,
            b.available_copies || '/' || b.total_copies AS stock
        FROM books b
        INNER JOIN authors a ON b.author_id = a.author_id
        INNER JOIN categories c ON b.category_id = c.category_id
        WHERE b.book_id = ?;
    """
    rows = _fetch_all(sql, (book_id,))
    return rows[0] if rows else None


def list_members() -> list[dict]:
    # Kayıtlı üyeleri listele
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
    # Ödünç kayıtlarını kitap, üye ve personel bilgileriyle listele
    sql = """
        SELECT
            l.loan_id,
            l.book_id,
            b.title AS book_title,
            l.member_id,
            m.first_name || ' ' || m.last_name AS member_name,
            l.staff_id,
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
    # Rezervasyon kayıtlarını kitap ve üye bilgileriyle listele
    sql = """
        SELECT
            r.reservation_id,
            r.book_id,
            b.title AS book_title,
            r.member_id,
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


# --- Parametreli Arama ve Filtreleme Sorguları ---

def filter_books(
    keyword: str = "",
    category_id: int | None = None,
    availability: str = "All",
) -> list[dict]:
    # Kitapları anahtar kelime, kategori ve stok durumuna göre filtrele
    conditions = []
    params: list = []

    cleaned = keyword.strip()
    if cleaned:
        pattern = f"%{cleaned}%"
        conditions.append(
            "(CAST(b.book_id AS TEXT) LIKE ? "
            "OR b.title LIKE ? "
            "OR b.isbn LIKE ? "
            "OR (a.first_name || ' ' || a.last_name) LIKE ? "
            "OR c.category_name LIKE ? "
            "OR b.publisher LIKE ? "
            "OR b.shelf_location LIKE ?)"
        )
        params.extend([pattern, pattern, pattern, pattern, pattern, pattern, pattern])

    if category_id is not None and int(category_id) > 0:
        conditions.append("b.category_id = ?")
        params.append(int(category_id))

    valid_avail = ("All", "Available", "Out of Stock")
    matched_avail = _match_choice(availability or "All", valid_avail)
    if not matched_avail:
        raise ValueError(f"Availability filter must be one of: {', '.join(valid_avail)}.")
    if matched_avail == "Available":
        conditions.append("b.available_copies > 0")
    elif matched_avail == "Out of Stock":
        conditions.append("b.available_copies = 0")

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = f"""
        SELECT
            b.book_id,
            b.isbn,
            b.title,
            b.author_id,
            a.first_name || ' ' || a.last_name AS author_name,
            b.category_id,
            c.category_name,
            b.publisher,
            b.publication_year,
            b.shelf_location,
            b.total_copies,
            b.available_copies,
            b.available_copies || '/' || b.total_copies AS stock
        FROM books b
        INNER JOIN authors a ON b.author_id = a.author_id
        INNER JOIN categories c ON b.category_id = c.category_id
        {where_clause}
        ORDER BY b.book_id;
    """
    return _fetch_all(sql, tuple(params))


def search_books(keyword: str) -> list[dict]:
    # Anahtar kelimeye göre kitap ara
    cleaned = keyword.strip()
    if not cleaned:
        raise ValueError("Search keyword cannot be empty.")
    return filter_books(keyword=cleaned)


def search_members(keyword: str = "", tier: str = "All", status: str = "All") -> list[dict]:
    # Üyeleri ID, ad, e-posta, üyelik türü ve duruma göre ara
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
            first_name,
            last_name,
            first_name || ' ' || last_name AS full_name,
            email,
            COALESCE(phone, '-') AS phone,
            membership_tier,
            membership_date,
            status
        FROM members
        {where_clause}
        ORDER BY member_id;
    """
    return _fetch_all(sql, tuple(params))


def search_loans(keyword: str = "", status: str = "All") -> list[dict]:
    # Ödünç kayıtlarını ID, kitap, üye, personel ve duruma göre ara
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
            l.book_id,
            b.title AS book_title,
            l.member_id,
            m.first_name || ' ' || m.last_name AS member_name,
            l.staff_id,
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


# --- Kitap Kataloğu Yazma İşlemleri ---

def add_book(
    isbn: str,
    title: str,
    author_id: int,
    category_id: int,
    publisher: str = "Academic Press",
    publication_year: str | int | None = None,
    shelf_location: str = "CS-A1",
    total_copies: int | str = 1,
) -> int:
    # Kataloğa yeni kitap ekle ve oluşan ID'yi döndür
    clean_isbn = isbn.strip()
    clean_title = title.strip()
    clean_pub = publisher.strip() or "Academic Press"
    clean_shelf = shelf_location.strip() or "CS-A1"

    if not clean_isbn or not clean_title:
        raise ValueError("ISBN and book title are required.")

    pub_year: int | None = None
    if publication_year is not None and str(publication_year).strip() != "":
        try:
            pub_year = int(str(publication_year).strip())
        except ValueError as err:
            raise ValueError("Publication year must be an integer between 1450 and 2100.") from err
        if pub_year < 1450 or pub_year > 2100:
            raise ValueError("Publication year must be between 1450 and 2100.")

    try:
        copies_int = int(str(total_copies).strip())
    except ValueError as err:
        raise ValueError("Total copies must be a positive integer.") from err
    if copies_int < 1:
        raise ValueError("Total copies must be at least 1.")

    with get_cursor(commit=True) as cursor:
        cursor.execute("SELECT author_id FROM authors WHERE author_id = ?;", (int(author_id),))
        if cursor.fetchone() is None:
            raise ValueError(f"Author ID {author_id} not found.")

        cursor.execute("SELECT category_id FROM categories WHERE category_id = ?;", (int(category_id),))
        if cursor.fetchone() is None:
            raise ValueError(f"Category ID {category_id} not found.")

        cursor.execute(
            """
            INSERT INTO books (
                isbn, title, author_id, category_id, publisher,
                publication_year, shelf_location, total_copies, available_copies
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                clean_isbn,
                clean_title,
                int(author_id),
                int(category_id),
                clean_pub,
                pub_year,
                clean_shelf,
                copies_int,
                copies_int,
            ),
        )
        return int(cursor.lastrowid)


def update_book(
    book_id: int,
    isbn: str = "",
    title: str = "",
    author_id: int | None = None,
    category_id: int | None = None,
    publisher: str = "",
    publication_year: str | int | None = None,
    shelf_location: str = "",
    total_copies: int | str | None = None,
) -> dict | None:
    # Ödünçteki kopya sayısını koruyarak kitap bilgilerini ve stoğunu güncelle
    with get_cursor(commit=True) as cursor:
        cursor.execute(
            """
            SELECT book_id, isbn, title, author_id, category_id, publisher,
                   publication_year, shelf_location, total_copies, available_copies
            FROM books
            WHERE book_id = ?;
            """,
            (book_id,),
        )
        current = cursor.fetchone()
        if current is None:
            return None

        new_isbn = isbn.strip() or current["isbn"]
        new_title = title.strip() or current["title"]
        new_author = int(author_id) if author_id is not None else int(current["author_id"])
        new_cat = int(category_id) if category_id is not None else int(current["category_id"])
        new_pub = publisher.strip() or current["publisher"]
        new_shelf = shelf_location.strip() or current["shelf_location"]

        if publication_year is None or str(publication_year).strip() == "":
            new_year = current["publication_year"]
        else:
            try:
                new_year = int(str(publication_year).strip())
            except ValueError as err:
                raise ValueError("Publication year must be an integer between 1450 and 2100.") from err
            if new_year < 1450 or new_year > 2100:
                raise ValueError("Publication year must be between 1450 and 2100.")

        borrowed_copies = int(current["total_copies"]) - int(current["available_copies"])
        if total_copies is None or str(total_copies).strip() == "":
            new_total = int(current["total_copies"])
        else:
            try:
                new_total = int(str(total_copies).strip())
            except ValueError as err:
                raise ValueError("Total copies must be a positive integer.") from err
            if new_total < 1:
                raise ValueError("Total copies must be at least 1.")
            if new_total < borrowed_copies:
                raise ValueError(
                    f"Total copies ({new_total}) cannot be less than currently borrowed copies ({borrowed_copies})."
                )
        new_avail = new_total - borrowed_copies

        cursor.execute("SELECT author_id FROM authors WHERE author_id = ?;", (new_author,))
        if cursor.fetchone() is None:
            raise ValueError(f"Author ID {new_author} not found.")

        cursor.execute("SELECT category_id FROM categories WHERE category_id = ?;", (new_cat,))
        if cursor.fetchone() is None:
            raise ValueError(f"Category ID {new_cat} not found.")

        cursor.execute(
            """
            UPDATE books
            SET isbn = ?, title = ?, author_id = ?, category_id = ?, publisher = ?,
                publication_year = ?, shelf_location = ?, total_copies = ?, available_copies = ?
            WHERE book_id = ?;
            """,
            (
                new_isbn,
                new_title,
                new_author,
                new_cat,
                new_pub,
                new_year,
                new_shelf,
                new_total,
                new_avail,
                book_id,
            ),
        )

    return get_book_by_id(book_id)


def delete_book(book_id: int) -> bool:
    # Kitabı ID ile sil (ödünç kaydı varsa ON DELETE RESTRICT engeller)
    with get_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM books WHERE book_id = ?;", (book_id,))
        return cursor.rowcount > 0


# --- Üye ve Ödünç Yazma İşlemleri ---

def _generate_member_id(cursor: sqlite3.Cursor, tier: str, reg_date: date) -> int:
    # YYTNNN formatında üye ID üret (YY: kayıt yılı, T: üyelik kodu, NNN: sıra)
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
    # Otomatik YYTNNN ID atayarak yeni üye kaydet
    fname = first_name.strip()
    lname = last_name.strip()
    clean_email = email.strip().lower()
    clean_tier = _match_choice(tier or "Student", VALID_TIERS)

    if not fname or not lname or "@" not in clean_email:
        raise ValueError("Valid first name, last name, and email are required.")
    if not clean_tier:
        raise ValueError(f"Membership tier must be one of: {', '.join(VALID_TIERS)}.")

    with get_cursor(commit=True) as cursor:
        today = date.today()
        member_id = _generate_member_id(cursor, clean_tier, today)
        cursor.execute(
            """
            INSERT INTO members (member_id, first_name, last_name, email, phone, membership_tier, membership_date)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (member_id, fname, lname, clean_email, phone.strip() or None, clean_tier, today.isoformat()),
        )
        return member_id


def borrow_book(book_id: int, member_id: int, staff_id: int, custom_due_date: str = "") -> dict:
    # Atomik ödünç verme: doğrulama, ödünç ekleme, stok düşürme ve aktif rezervasyon kapama
    with get_cursor(commit=True) as cursor:
        cursor.execute("SELECT first_name, last_name, status FROM members WHERE member_id = ?;", (member_id,))
        member = cursor.fetchone()
        if member is None:
            raise ValueError(f"Member ID {member_id} not found.")
        if member["status"] != "Active":
            raise ValueError("Suspended members cannot borrow books.")

        cursor.execute("SELECT title, available_copies FROM books WHERE book_id = ?;", (book_id,))
        book = cursor.fetchone()
        if book is None:
            raise ValueError(f"Book ID {book_id} not found.")
        if book["available_copies"] <= 0:
            raise ValueError("No available copies left for this book.")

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
        cursor.execute(
            """
            UPDATE reservations
            SET status = 'Fulfilled'
            WHERE book_id = ? AND member_id = ? AND status = 'Active';
            """,
            (book_id, member_id),
        )
        return {
            "loan_id": loan_id,
            "book_title": book["title"],
            "member_name": f"{member['first_name']} {member['last_name']}",
            "loan_date": today.isoformat(),
            "due_date": due.isoformat(),
        }


def return_book(loan_id: int) -> dict:
    # Atomik kitap iadesi: iade kaydı, stok artışı ve gecikme varsa ceza oluşturma/güncelleme
    with get_cursor(commit=True) as cursor:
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

        cursor.execute(
            "UPDATE loans SET status = 'Returned', return_date = ? WHERE loan_id = ?;",
            (today.isoformat(), loan_id),
        )
        cursor.execute(
            "UPDATE books SET available_copies = available_copies + 1 WHERE book_id = ?;",
            (loan["book_id"],),
        )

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

        return {
            "loan_id": loan_id,
            "book_title": loan["title"],
            "return_date": today.isoformat(),
            "overdue_days": overdue_days,
            "fine_amount": fine_amount,
        }


def update_member(
    member_id: int,
    first_name: str = "",
    last_name: str = "",
    email: str = "",
    phone: str = "",
    membership_tier: str = "",
    status: str = "",
) -> dict | None:
    # Üye alanlarını güncelle; üyelik türü değişirse YYTNNN ID yenile (ON UPDATE CASCADE)
    with get_cursor(commit=True) as cursor:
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

        new_id = member_id
        if new_tier != current["membership_tier"]:
            reg_date = datetime.strptime(current["membership_date"], "%Y-%m-%d").date()
            new_id = _generate_member_id(cursor, new_tier, reg_date)

        cursor.execute(
            """
            UPDATE members
            SET member_id = ?, first_name = ?, last_name = ?, email = ?, phone = ?, membership_tier = ?, status = ?
            WHERE member_id = ?;
            """,
            (new_id, new_fname, new_lname, new_email, new_phone, new_tier, new_status, member_id),
        )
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


def update_member_status(member_id: int, new_status: str) -> bool:
    # Üyenin hesap durumunu güncelle
    clean_status = _match_choice(new_status, VALID_STATUSES)
    if not clean_status:
        raise ValueError(f"Status must be one of: {', '.join(VALID_STATUSES)}.")

    with get_cursor(commit=True) as cursor:
        cursor.execute(
            "UPDATE members SET status = ? WHERE member_id = ?;",
            (clean_status, member_id),
        )
        return cursor.rowcount > 0


def delete_member(member_id: int) -> bool:
    # Üyeyi ID ile sil (bağlı kaydı varsa ON DELETE RESTRICT engeller)
    with get_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM members WHERE member_id = ?;", (member_id,))
        return cursor.rowcount > 0


# --- Personel Yönetimi ve YYRNNN ID Üretimi ---

def get_manager_stats() -> dict:
    # Yönetici görünümü için özet personel ve işlem istatistiklerini getir
    sql = """
        SELECT
            (SELECT COUNT(*) FROM staff) AS total_staff,
            (SELECT COUNT(DISTINCT role) FROM staff) AS active_roles,
            (SELECT COUNT(*) FROM loans) AS total_loans_handled,
            (SELECT COUNT(*) FROM members) AS total_members;
    """
    return _fetch_all(sql)[0]


def search_staff(keyword: str = "", role: str = "All") -> list[dict]:
    # Personelleri ID, ad, e-posta ve göreve göre ara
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
    # YYRNNN formatında personel ID üret (YY: giriş yılı, R: görev kodu 5-8, NNN: sıra)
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
    # Otomatik YYRNNN ID atayarak yeni personel ekle
    fname = first_name.strip()
    lname = last_name.strip()
    clean_email = email.strip().lower()
    clean_role = _match_choice(role, VALID_STAFF_ROLES)

    if not fname or not lname or "@" not in clean_email:
        raise ValueError("Valid first name, last name, and email are required.")
    if not clean_role:
        raise ValueError(f"Staff role must be one of: {', '.join(VALID_STAFF_ROLES)}.")

    with get_cursor(commit=True) as cursor:
        today = date.today()
        staff_id = _generate_staff_id(cursor, clean_role, today)
        cursor.execute(
            """
            INSERT INTO staff (staff_id, first_name, last_name, email, role, hire_date)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (staff_id, fname, lname, clean_email, clean_role, today.isoformat()),
        )
        return staff_id


def get_staff_by_id(staff_id: int) -> dict | None:
    # ID'ye göre tek personelin detaylarını getir
    sql = """
        SELECT
            staff_id,
            first_name,
            last_name,
            first_name || ' ' || last_name AS full_name,
            email,
            role,
            hire_date
        FROM staff
        WHERE staff_id = ?;
    """
    rows = _fetch_all(sql, (staff_id,))
    return rows[0] if rows else None


def update_staff(
    staff_id: int,
    first_name: str = "",
    last_name: str = "",
    email: str = "",
    role: str = "",
) -> dict | None:
    # Personel alanlarını güncelle; görev değişirse YYRNNN ID yenile (ON UPDATE CASCADE)
    with get_cursor(commit=True) as cursor:
        cursor.execute(
            "SELECT staff_id, first_name, last_name, email, role, hire_date FROM staff WHERE staff_id = ?;",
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

        new_id = staff_id
        if new_role != current["role"]:
            hire_dt = datetime.strptime(current["hire_date"], "%Y-%m-%d").date()
            new_id = _generate_staff_id(cursor, new_role, hire_dt)

        cursor.execute(
            """
            UPDATE staff
            SET staff_id = ?, first_name = ?, last_name = ?, email = ?, role = ?
            WHERE staff_id = ?;
            """,
            (new_id, new_fname, new_lname, new_email, new_role, staff_id),
        )
        return {
            "old_staff_id": staff_id,
            "staff_id": new_id,
            "id_changed": new_id != staff_id,
            "full_name": f"{new_fname} {new_lname}",
            "email": new_email,
            "role": new_role,
            "hire_date": current["hire_date"],
        }


def delete_staff(staff_id: int) -> bool:
    # Personeli ID ile sil (işlem kaydı varsa ON DELETE RESTRICT engeller)
    with get_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM staff WHERE staff_id = ?;", (staff_id,))
        return cursor.rowcount > 0


# --- Rezervasyon ve Ceza İşlemleri ---

def search_reservations(keyword: str = "", status: str = "All") -> list[dict]:
    # Rezervasyonları ID, üye ID, kitap adı, üye adı ve duruma göre ara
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
            r.book_id,
            b.title AS book_title,
            r.member_id,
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
    # Cezaları ceza ID, ödünç ID, üye ID, kitap adı, üye adı ve duruma göre ara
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
            f.member_id,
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


def add_reservation(book_id: int, member_id: int, expiry_date: str = "") -> dict:
    # Uygun üye ve kitap için yeni aktif rezervasyon oluştur
    with get_cursor(commit=True) as cursor:
        cursor.execute("SELECT first_name, last_name, status FROM members WHERE member_id = ?;", (member_id,))
        member = cursor.fetchone()
        if member is None:
            raise ValueError(f"Member ID {member_id} not found.")
        if member["status"] != "Active":
            raise ValueError("Suspended members cannot place reservations.")

        cursor.execute("SELECT title FROM books WHERE book_id = ?;", (book_id,))
        book = cursor.fetchone()
        if book is None:
            raise ValueError(f"Book ID {book_id} not found.")

        cursor.execute(
            "SELECT reservation_id FROM reservations WHERE book_id = ? AND member_id = ? AND status = 'Active';",
            (book_id, member_id),
        )
        if cursor.fetchone() is not None:
            raise ValueError("This member already has an active reservation for the selected book.")

        today = date.today()
        cleaned_exp = expiry_date.strip()
        if cleaned_exp:
            try:
                exp_dt = datetime.strptime(cleaned_exp, "%Y-%m-%d").date()
            except ValueError as err:
                raise ValueError("Expiry date must be in YYYY-MM-DD format.") from err
            if exp_dt < today:
                raise ValueError("Expiry date cannot be earlier than the reservation date.")
        else:
            exp_dt = today + timedelta(days=7)

        cursor.execute(
            """
            INSERT INTO reservations (book_id, member_id, reservation_date, expiry_date, status)
            VALUES (?, ?, ?, ?, 'Active');
            """,
            (book_id, member_id, today.isoformat(), exp_dt.isoformat()),
        )
        res_id = int(cursor.lastrowid)
        return {
            "reservation_id": res_id,
            "book_title": book["title"],
            "member_name": f"{member['first_name']} {member['last_name']}",
            "reservation_date": today.isoformat(),
            "expiry_date": exp_dt.isoformat(),
            "status": "Active",
        }


def delete_reservation(reservation_id: int) -> bool:
    # Rezervasyon kaydını ID ile sil
    with get_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM reservations WHERE reservation_id = ?;", (reservation_id,))
        return cursor.rowcount > 0


def delete_fine(fine_id: int) -> bool:
    # Ceza kaydını ID ile sil
    with get_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM fines WHERE fine_id = ?;", (fine_id,))
        return cursor.rowcount > 0


def update_reservation_manual(
    reservation_id: int,
    new_status: str = "",
    new_expiry_date: str = "",
) -> dict | None:
    # Rezervasyon durumunu ve/veya son geçerlilik tarihini güncelle
    with get_cursor(commit=True) as cursor:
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

        try:
            exp_dt = datetime.strptime(expiry_val, "%Y-%m-%d").date()
        except ValueError as err:
            raise ValueError("Expiry date must be in YYYY-MM-DD format.") from err
        res_dt = datetime.strptime(current["reservation_date"], "%Y-%m-%d").date()
        if exp_dt < res_dt:
            raise ValueError(
                f"Expiry date ({expiry_val}) cannot be earlier than reservation date ({current['reservation_date']})."
            )

        cursor.execute(
            "UPDATE reservations SET status = ?, expiry_date = ? WHERE reservation_id = ?;",
            (status_val, expiry_val, reservation_id),
        )
        return {
            "reservation_id": reservation_id,
            "status": status_val,
            "expiry_date": expiry_val,
        }


def update_fine_manual(
    fine_id: int,
    new_status: str = "",
    new_amount: str = "",
) -> dict | None:
    # Ceza ödeme durumunu ve/veya tutarını güncelle
    with get_cursor(commit=True) as cursor:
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

        # paid_date alanını ödeme durumu ve paid_date >= issued_date kısıtıyla uyumlu tut
        today_str = date.today().isoformat()
        if status_val == "Unpaid":
            paid_date_val = None
        else:
            paid_date_val = max(today_str, current["issued_date"])

        cursor.execute(
            "UPDATE fines SET status = ?, amount = ?, paid_date = ? WHERE fine_id = ?;",
            (status_val, amount_val, paid_date_val, fine_id),
        )
        return {
            "fine_id": fine_id,
            "status": status_val,
            "amount": amount_val,
            "paid_date": paid_date_val or "-",
        }


def auto_sync_reservations_and_fines() -> dict:
    # Süresi geçen rezervasyonları, geciken ödünçleri ve ödenmemiş cezaları senkronize et
    with get_cursor(commit=True) as cursor:
        today = date.today()
        today_str = today.isoformat()

        cursor.execute(
            "UPDATE reservations SET status = 'Expired' WHERE status = 'Active' AND expiry_date < ?;",
            (today_str,),
        )
        expired_reservations = cursor.rowcount

        cursor.execute(
            "UPDATE loans SET status = 'Overdue' WHERE status = 'Borrowed' AND due_date < ?;",
            (today_str,),
        )
        overdue_marked = cursor.rowcount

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

        return {
            "expired_reservations": expired_reservations,
            "overdue_marked": overdue_marked,
            "fines_synced": fines_synced,
        }


# --- GROUP BY Özet Analitik Rapor Sorguları ---

REPORT_SQL_CATEGORY = """SELECT
    c.category_id,
    c.category_name,
    COUNT(b.book_id) AS title_count,
    COALESCE(SUM(b.total_copies), 0) AS total_copies,
    COALESCE(SUM(b.available_copies), 0) AS available_copies,
    COALESCE(SUM(COALESCE(lc.loan_count, 0)), 0) AS total_loans,
    ROUND(COALESCE(AVG(b.total_copies), 0), 1) AS avg_copies
FROM categories c
LEFT JOIN books b ON c.category_id = b.category_id
LEFT JOIN (
    SELECT book_id, COUNT(loan_id) AS loan_count
    FROM loans
    GROUP BY book_id
) lc ON b.book_id = lc.book_id
GROUP BY c.category_id, c.category_name
ORDER BY total_loans DESC, title_count DESC;"""

REPORT_SQL_TIER = """SELECT
    m.membership_tier,
    COUNT(m.member_id) AS member_count,
    SUM(CASE WHEN m.status = 'Active' THEN 1 ELSE 0 END) AS active_members,
    COALESCE(SUM(COALESCE(ls.loan_count, 0)), 0) AS total_loans,
    COALESCE(SUM(COALESCE(ls.overdue_count, 0)), 0) AS overdue_loans,
    ROUND(COALESCE(AVG(COALESCE(ls.loan_count, 0)), 0), 2) AS avg_loans,
    ROUND(COALESCE(SUM(COALESCE(fs.total_fines, 0)), 0), 2) AS total_fines,
    ROUND(COALESCE(SUM(COALESCE(fs.unpaid_fines, 0)), 0), 2) AS unpaid_fines
FROM members m
LEFT JOIN (
    SELECT
        member_id,
        COUNT(loan_id) AS loan_count,
        SUM(CASE WHEN status = 'Overdue' THEN 1 ELSE 0 END) AS overdue_count
    FROM loans
    GROUP BY member_id
) ls ON m.member_id = ls.member_id
LEFT JOIN (
    SELECT
        member_id,
        SUM(amount) AS total_fines,
        SUM(CASE WHEN status = 'Unpaid' THEN amount ELSE 0 END) AS unpaid_fines
    FROM fines
    GROUP BY member_id
) fs ON m.member_id = fs.member_id
GROUP BY m.membership_tier
ORDER BY total_loans DESC;"""

REPORT_SQL_STAFF = """SELECT
    s.staff_id,
    s.first_name || ' ' || s.last_name AS staff_name,
    s.role,
    COUNT(l.loan_id) AS loans_processed,
    SUM(CASE WHEN l.status = 'Borrowed' THEN 1 ELSE 0 END) AS active_loans,
    SUM(CASE WHEN l.status = 'Returned' THEN 1 ELSE 0 END) AS returned_loans,
    SUM(CASE WHEN l.status = 'Overdue' THEN 1 ELSE 0 END) AS overdue_loans,
    ROUND(COALESCE(SUM(f.amount), 0), 2) AS related_fines
FROM staff s
LEFT JOIN loans l ON s.staff_id = l.staff_id
LEFT JOIN fines f ON l.loan_id = f.loan_id
GROUP BY s.staff_id, s.first_name, s.last_name, s.role
ORDER BY loans_processed DESC, s.staff_id ASC;"""

REPORT_SQL_TOP_BOOKS = """SELECT
    b.book_id,
    b.title,
    a.first_name || ' ' || a.last_name AS author_name,
    c.category_name,
    COUNT(l.loan_id) AS borrow_count,
    b.available_copies || '/' || b.total_copies AS stock
FROM books b
INNER JOIN authors a ON b.author_id = a.author_id
INNER JOIN categories c ON b.category_id = c.category_id
LEFT JOIN loans l ON b.book_id = l.book_id
GROUP BY b.book_id, b.title, author_name, c.category_name, b.available_copies, b.total_copies
ORDER BY borrow_count DESC, b.title ASC
LIMIT ?;"""


def get_category_summary_report() -> list[dict]:
    # Kategori bazında kitap, kopya ve ödünç toplamlarını getir
    return _fetch_all(REPORT_SQL_CATEGORY)


def get_membership_tier_report() -> list[dict]:
    # Üyelik türü bazında üye sayısı, ödünç etkinliği ve ceza toplamlarını getir
    return _fetch_all(REPORT_SQL_TIER)


def get_staff_workload_report() -> list[dict]:
    # Personel bazında işlenen ödünç ve ilişkili ceza toplamlarını getir
    return _fetch_all(REPORT_SQL_STAFF)


def get_top_borrowed_books_report(limit: int = 10) -> list[dict]:
    # En çok ödünç alınan kitapları azalan sırayla getir
    if limit < 1:
        raise ValueError("Limit must be at least 1.")
    return _fetch_all(REPORT_SQL_TOP_BOOKS, (int(limit),))
