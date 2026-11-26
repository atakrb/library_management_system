-- ============================================================================
-- COMP337 Database Management Systems - Term Project (Part 1)
-- Comprehensive Library Management System - Rich Seed Data for All 8 Tables
-- ============================================================================

PRAGMA foreign_keys = ON;

-- 1. Seed Authors (8 Authors)
INSERT INTO authors (first_name, last_name, nationality, birth_year) VALUES
    ('Abraham',  'Silberschatz', 'American', 1952),
    ('Robert',   'Martin',       'American', 1952),
    ('Martin',   'Kleppmann',    'German',   1983),
    ('Thomas',   'Cormen',       'American', 1956),
    ('Frank',    'Herbert',      'American', 1920),
    ('George',   'Orwell',       'British',  1903),
    ('Yuval',    'Harari',       'Israeli',  1976),
    ('Andrew',   'Hunt',         'American', 1964);

-- 2. Seed Categories (6 Categories)
INSERT INTO categories (category_name, description) VALUES
    ('Database & Distributed Systems', 'Relational theory, SQL, transaction processing, and distributed data systems'),
    ('Software Engineering',           'Clean code, software architecture, design patterns, and agile practices'),
    ('Algorithms & Theory',            'Data structures, computational complexity, and graph algorithms'),
    ('Science Fiction',                'Speculative fiction, futuristic worlds, and classic space opera'),
    ('Classic Literature',             'Timeless literary works, dystopian fiction, and historical classics'),
    ('History & Philosophy',           'Human history, societal evolution, and cognitive revolutions');

-- 3. Seed Books (10 Books)
-- Note: available_copies = total_copies - active loans ('Borrowed' or 'Overdue')
INSERT INTO books (isbn, title, author_id, category_id, publisher, publication_year, shelf_location, total_copies, available_copies) VALUES
    ('978-0078022159', 'Database System Concepts',                  1, 1, 'McGraw-Hill',       2019, 'CS-DB-01', 4, 3), -- 1 Borrowed (Loan #1)
    ('978-0132350884', 'Clean Code: Agile Software Craftsmanship',  2, 2, 'Prentice Hall',     2008, 'CS-SE-01', 3, 2), -- 1 Overdue  (Loan #2)
    ('978-1449373320', 'Designing Data-Intensive Applications',     3, 1, 'O''Reilly Media',   2017, 'CS-DB-02', 2, 0), -- 2 Borrowed (Loans #3, #8) -> 0 available (Great for Reservation tests!)
    ('978-0262046305', 'Introduction to Algorithms (CLRS)',         4, 3, 'MIT Press',         2022, 'CS-AL-01', 4, 3), -- 1 Borrowed (Loan #6)
    ('978-0441172719', 'Dune',                                      5, 4, 'Ace Books',         1965, 'FIC-SF-01', 5, 4), -- 1 Borrowed (Loan #9)
    ('978-0451524935', '1984',                                      6, 5, 'Signet Classics',   1949, 'LIT-CL-01', 4, 4), -- 0 active   (Loan #4 Returned)
    ('978-0062316097', 'Sapiens: A Brief History of Humankind',     7, 6, 'Harper',            2014, 'HIS-PH-01', 3, 2), -- 1 Overdue  (Loan #5)
    ('978-0135957059', 'The Pragmatic Programmer',                  8, 2, 'Addison-Wesley',    2019, 'CS-SE-02', 3, 3), -- 0 active   (Loan #7 Returned)
    ('978-1119800361', 'Operating System Concepts',                 1, 1, 'Wiley',             2021, 'CS-OS-01', 2, 2), -- 0 active
    ('978-0451526342', 'Animal Farm',                               6, 5, 'Signet Classics',   1945, 'LIT-CL-02', 3, 3); -- 0 active   (Loan #10 Returned)

-- 4. Seed Members (8 Members)
-- Member #8 (Hannah Abbott) has zero loans, reservations, or fines so she can be deleted cleanly.
INSERT INTO members (first_name, last_name, email, phone, membership_tier, membership_date, status) VALUES
    ('Alice',   'Johnson', 'alice.johnson@university.edu',  '+1-555-0101', 'Student',    '2025-09-10', 'Active'),
    ('Bob',     'Smith',   'bob.smith@university.edu',      '+1-555-0102', 'Faculty',    '2025-10-05', 'Active'),
    ('Charlie', 'Davis',   'charlie.davis@university.edu',  '+1-555-0103', 'Student',    '2025-11-12', 'Suspended'),
    ('Diana',   'Evans',   'diana.evans@university.edu',    '+1-555-0104', 'Researcher', '2026-01-15', 'Active'),
    ('Ethan',   'Brooks',  'ethan.brooks@university.edu',   '+1-555-0105', 'Student',    '2026-02-20', 'Active'),
    ('Fiona',   'Clark',   'fiona.clark@university.edu',    '+1-555-0106', 'Faculty',    '2026-03-01', 'Active'),
    ('George',  'Miller',  'george.miller@university.edu',  '+1-555-0107', 'Student',    '2026-04-12', 'Active'),
    ('Hannah',  'Abbott',  'hannah.abbott@university.edu',  '+1-555-0108', 'Student',    '2026-05-01', 'Active');

-- 5. Seed Staff (4 Staff Members)
INSERT INTO staff (first_name, last_name, email, role, hire_date) VALUES
    ('Sarah',  'Connor', 'sarah.connor@library.edu',  'Head Librarian',        '2020-08-15'),
    ('Marcus', 'Wright', 'marcus.wright@library.edu', 'Circulation Officer',   '2022-01-10'),
    ('Elena',  'Fisher', 'elena.fisher@library.edu',  'Cataloging Specialist', '2023-03-22'),
    ('Victor', 'Sullivan', 'victor.sullivan@library.edu', 'Archivist',         '2019-11-01');

-- 6. Seed Loans (10 Loans covering 'Borrowed', 'Overdue', and 'Returned')
INSERT INTO loans (book_id, member_id, staff_id, loan_date, due_date, return_date, status) VALUES
    (1,  1, 1, '2026-11-16', '2026-11-30', NULL,         'Borrowed'), -- Loan #1: Alice -> Database System Concepts
    (2,  3, 2, '2026-10-01', '2026-10-15', NULL,         'Overdue'),  -- Loan #2: Charlie -> Clean Code (Overdue)
    (3,  2, 2, '2026-11-18', '2026-12-02', NULL,         'Borrowed'), -- Loan #3: Bob -> DDIA (Copy 1/2)
    (6,  1, 1, '2026-10-10', '2026-10-24', '2026-10-20', 'Returned'), -- Loan #4: Alice -> 1984 (Returned on time)
    (7,  4, 3, '2026-10-20', '2026-11-03', NULL,         'Overdue'),  -- Loan #5: Diana -> Sapiens (Overdue)
    (4,  5, 2, '2026-11-20', '2026-12-04', NULL,         'Borrowed'), -- Loan #6: Ethan -> CLRS Algorithms
    (8,  2, 1, '2026-09-01', '2026-09-15', '2026-09-22', 'Returned'), -- Loan #7: Bob -> Pragmatic Programmer (Returned 7 days late)
    (3,  6, 2, '2026-11-19', '2026-12-03', NULL,         'Borrowed'), -- Loan #8: Fiona -> DDIA (Copy 2/2)
    (5,  7, 3, '2026-11-21', '2026-12-05', NULL,         'Borrowed'), -- Loan #9: George -> Dune
    (10, 6, 1, '2026-10-01', '2026-10-15', '2026-10-20', 'Returned'); -- Loan #10: Fiona -> Animal Farm (Returned 5 days late)

-- 7. Seed Reservations (4 Reservations across 'Active', 'Fulfilled', 'Cancelled')
INSERT INTO reservations (book_id, member_id, reservation_date, expiry_date, status) VALUES
    (3, 1, '2026-11-22', '2026-12-06', 'Active'),    -- Alice reserved DDIA (since 0 copies available)
    (3, 5, '2026-11-23', '2026-12-07', 'Active'),    -- Ethan reserved DDIA
    (1, 2, '2026-11-01', '2026-11-08', 'Fulfilled'), -- Bob's earlier reservation
    (5, 4, '2026-11-10', '2026-11-17', 'Cancelled'); -- Diana cancelled her Dune reservation

-- 8. Seed Fines (4 Fines covering 'Unpaid', 'Paid', 'Waived')
INSERT INTO fines (loan_id, member_id, amount, issued_date, paid_date, status) VALUES
    (2,  3, 63.00, '2026-10-16', NULL,         'Unpaid'), -- Charlie's overdue Clean Code fine
    (5,  4, 34.50, '2026-11-04', NULL,         'Unpaid'), -- Diana's overdue Sapiens fine
    (7,  2, 10.50, '2026-09-22', '2026-09-23', 'Paid'),   -- Bob paid his 7-day late return fine ($1.50/day)
    (10, 6,  7.50, '2026-10-20', '2026-10-21', 'Waived'); -- Fiona's first late fine waived by Head Librarian
