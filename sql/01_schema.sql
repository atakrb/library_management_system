-- ============================================================================
-- COMP337 Database Management Systems - Term Project (Part 1)
-- Comprehensive Library Management System - 8-Table 3NF Relational Schema
-- ============================================================================

PRAGMA foreign_keys = ON;

-- Drop existing tables in safe reverse dependency order
DROP TABLE IF EXISTS fines;
DROP TABLE IF EXISTS reservations;
DROP TABLE IF EXISTS loans;
DROP TABLE IF EXISTS books;
DROP TABLE IF EXISTS staff;
DROP TABLE IF EXISTS members;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS authors;

-- 1. Authors Table
CREATE TABLE authors (
    author_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name  TEXT    NOT NULL,
    last_name   TEXT    NOT NULL,
    nationality TEXT,
    birth_year  INTEGER CHECK (birth_year IS NULL OR (birth_year >= 1000 AND birth_year <= 2100))
);

-- 2. Categories Table
CREATE TABLE categories (
    category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name TEXT    NOT NULL UNIQUE,
    description   TEXT
);

-- 3. Books Table
CREATE TABLE books (
    book_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    isbn             TEXT    NOT NULL UNIQUE,
    title            TEXT    NOT NULL,
    author_id        INTEGER NOT NULL,
    category_id      INTEGER NOT NULL,
    publisher        TEXT    NOT NULL DEFAULT 'Academic Press',
    publication_year INTEGER CHECK (publication_year IS NULL OR (publication_year >= 1450 AND publication_year <= 2100)),
    shelf_location   TEXT    NOT NULL DEFAULT 'CS-A1',
    total_copies     INTEGER NOT NULL CHECK (total_copies >= 1),
    available_copies INTEGER NOT NULL CHECK (available_copies >= 0 AND available_copies <= total_copies),
    FOREIGN KEY (author_id)   REFERENCES authors (author_id)     ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (category_id) REFERENCES categories (category_id) ON DELETE RESTRICT ON UPDATE CASCADE
);

-- 4. Members Table
CREATE TABLE members (
    member_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name      TEXT    NOT NULL,
    last_name       TEXT    NOT NULL,
    email           TEXT    NOT NULL UNIQUE,
    phone           TEXT,
    membership_tier TEXT    NOT NULL DEFAULT 'Student' CHECK (membership_tier IN ('Student', 'Faculty', 'Researcher')),
    membership_date TEXT    NOT NULL DEFAULT (CURRENT_DATE),
    status          TEXT    NOT NULL DEFAULT 'Active' CHECK (status IN ('Active', 'Suspended'))
);

-- 5. Staff Table
CREATE TABLE staff (
    staff_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT    NOT NULL,
    last_name  TEXT    NOT NULL,
    email      TEXT    NOT NULL UNIQUE,
    role       TEXT    NOT NULL CHECK (role IN ('Head Librarian', 'Circulation Officer', 'Cataloging Specialist', 'Archivist')),
    hire_date  TEXT    NOT NULL DEFAULT (CURRENT_DATE)
);

-- 6. Loans Table
CREATE TABLE loans (
    loan_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id     INTEGER NOT NULL,
    member_id   INTEGER NOT NULL,
    staff_id    INTEGER NOT NULL,
    loan_date   TEXT    NOT NULL DEFAULT (CURRENT_DATE),
    due_date    TEXT    NOT NULL,
    return_date TEXT,
    status      TEXT    NOT NULL DEFAULT 'Borrowed' CHECK (status IN ('Borrowed', 'Returned', 'Overdue')),
    CHECK (due_date >= loan_date),
    CHECK (return_date IS NULL OR return_date >= loan_date),
    FOREIGN KEY (book_id)   REFERENCES books (book_id)     ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (member_id) REFERENCES members (member_id) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (staff_id)  REFERENCES staff (staff_id)    ON DELETE RESTRICT ON UPDATE CASCADE
);

-- 7. Reservations Table
CREATE TABLE reservations (
    reservation_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id          INTEGER NOT NULL,
    member_id        INTEGER NOT NULL,
    reservation_date TEXT    NOT NULL DEFAULT (CURRENT_DATE),
    expiry_date      TEXT    NOT NULL,
    status           TEXT    NOT NULL DEFAULT 'Active' CHECK (status IN ('Active', 'Fulfilled', 'Cancelled', 'Expired')),
    CHECK (expiry_date >= reservation_date),
    FOREIGN KEY (book_id)   REFERENCES books (book_id)     ON DELETE CASCADE  ON UPDATE CASCADE,
    FOREIGN KEY (member_id) REFERENCES members (member_id) ON DELETE RESTRICT ON UPDATE CASCADE
);

-- 8. Fines Table
CREATE TABLE fines (
    fine_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    loan_id     INTEGER NOT NULL UNIQUE,
    member_id   INTEGER NOT NULL,
    amount      REAL    NOT NULL CHECK (amount > 0),
    issued_date TEXT    NOT NULL DEFAULT (CURRENT_DATE),
    paid_date   TEXT,
    status      TEXT    NOT NULL DEFAULT 'Unpaid' CHECK (status IN ('Unpaid', 'Paid', 'Waived')),
    CHECK (paid_date IS NULL OR paid_date >= issued_date),
    FOREIGN KEY (loan_id)   REFERENCES loans (loan_id)     ON DELETE CASCADE  ON UPDATE CASCADE,
    FOREIGN KEY (member_id) REFERENCES members (member_id) ON DELETE RESTRICT ON UPDATE CASCADE
);

-- Performance Indexes on Foreign Keys & Frequently Searched Columns
CREATE INDEX idx_books_author      ON books (author_id);
CREATE INDEX idx_books_category    ON books (category_id);
CREATE INDEX idx_loans_member      ON loans (member_id);
CREATE INDEX idx_loans_book        ON loans (book_id);
CREATE INDEX idx_loans_status      ON loans (status);
CREATE INDEX idx_reservations_book ON reservations (book_id);
CREATE INDEX idx_fines_member      ON fines (member_id);
