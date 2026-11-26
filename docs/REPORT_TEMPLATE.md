# COMP337 Database Management Systems
## Term Project — Part 1: Database Setup and Programming Language Connectivity

**Project Title:** Library Management System  
**Course:** COMP337 Database Management Systems (2026–27 Fall Semester)  
**Submission Date:** November 26, 2026  
**Submission File Name:** `23121141_23121103.pdf`

### Team Members

| Student Name | Student Number | Contributions |
| :--- | :--- | :--- |
| **Ata KARABULUT** | `23121141` | Database schema design (`01_schema.sql`), integrity constraints, sample data (`02_sample_data.sql`), database connection manager (`database.py`), and catalog/member queries (`catalog_repo.py`, `people_repo.py`). |
| **Arda SARISAKALOĞLU** | `23121103` | Circulation queries (`circulation_repo.py`), transaction and business logic (`library_service.py`), terminal user interface (`menus.py`, `console_theme.py`), error handling (`exceptions.py`), and test verification. |

---

## 1. Selected Topic, Programming Language, and RDBMS

- **Selected Topic:** Library Management
- **Programming Language:** Python 3 (using the standard `sqlite3` module for database connectivity and `rich` for clear terminal table formatting)
- **RDBMS:** SQLite 3 (with `PRAGMA foreign_keys = ON;` enabled on every connection)

---

## 2. Application Purpose and Main Operations (Task 1)

The goal of our **Library Management System** is to manage a university library's book inventory, authors, categories, registered members, staff, borrowing operations (loans), book hold requests (reservations), and overdue late fees (fines).

The main operations supported by the program are:
1. **Book & Catalog Management:** Listing all books with their author names, categories, and available copy counts; searching books by keyword (title, author, ISBN, or category); adding new books; and updating total/available copy counts.
2. **Member & Staff Management:** Listing registered library members and staff; searching members by name or email; registering new members (`INSERT`); updating member status (`Active` / `Suspended`); and deleting members (`DELETE`) while respecting foreign key rules.
3. **Circulation (Borrow & Return):**
   - **Borrowing a Book:** Checks if the member is active and if `available_copies > 0`, then inserts a new loan record (`INSERT`) and decreases `available_copies` by 1 (`UPDATE`) inside a single transaction.
   - **Returning a Book:** Marks the loan as `'Returned'` (`UPDATE`), increases `available_copies` by 1, and automatically calculates a late fine (\$1.50 per overdue day) if returned after `due_date`.
4. **Reservations & Fines:** Placing a hold reservation on books with `0` available copies, cancelling reservations, and recording fine payments.

---

## 3. Database Design and Integrity Constraints (Tasks 2 & 3)

Although the assignment requires at least 5 related tables, we designed **8 related tables** in 3rd Normal Form (3NF) in `sql/01_schema.sql` and populated them with sample records in `sql/02_sample_data.sql`:

1. **`authors`**: Stores book authors.
   - **Primary Key:** `author_id`
   - **Constraints:** `first_name NOT NULL`, `last_name NOT NULL`, `CHECK (birth_year >= 1000 AND birth_year <= 2100)`
2. **`categories`**: Stores book genres/subjects.
   - **Primary Key:** `category_id`
   - **Constraints:** `category_name NOT NULL UNIQUE`
3. **`books`**: Stores book details and copy counts.
   - **Primary Key:** `book_id`
   - **Foreign Keys:** `author_id` references `authors(author_id)`, `category_id` references `categories(category_id)` (`ON DELETE RESTRICT ON UPDATE CASCADE`)
   - **Constraints:** `isbn NOT NULL UNIQUE`, `CHECK (total_copies >= 1)`, `CHECK (available_copies >= 0 AND available_copies <= total_copies)`
4. **`members`**: Stores student, faculty, and researcher borrowers.
   - **Primary Key:** `member_id`
   - **Constraints:** `email NOT NULL UNIQUE`, `CHECK (membership_tier IN ('Student', 'Faculty', 'Researcher'))`, `CHECK (status IN ('Active', 'Suspended'))`
5. **`staff`**: Stores library employees who process loans.
   - **Primary Key:** `staff_id`
   - **Constraints:** `email NOT NULL UNIQUE`, `CHECK (role IN ('Head Librarian', 'Circulation Officer', 'Cataloging Specialist', 'Archivist'))`
6. **`loans`**: Tracks borrowed books and due/return dates.
   - **Primary Key:** `loan_id`
   - **Foreign Keys:** `book_id` references `books(book_id)`, `member_id` references `members(member_id)`, `staff_id` references `staff(staff_id)` (`ON DELETE RESTRICT`)
   - **Constraints:** `CHECK (due_date >= loan_date)`, `CHECK (status IN ('Borrowed', 'Returned', 'Overdue'))`
7. **`reservations`**: Tracks hold requests made by members for books.
   - **Primary Key:** `reservation_id`
   - **Foreign Keys:** `book_id` references `books(book_id)` (`ON DELETE CASCADE`), `member_id` references `members(member_id)` (`ON DELETE RESTRICT`)
   - **Constraints:** `CHECK (expiry_date >= reservation_date)`, `CHECK (status IN ('Active', 'Fulfilled', 'Cancelled', 'Expired'))`
8. **`fines`**: Tracks overdue penalties linked to a loan.
   - **Primary Key:** `fine_id`
   - **Foreign Keys:** `loan_id` references `loans(loan_id)` (`UNIQUE`, `ON DELETE CASCADE`), `member_id` references `members(member_id)` (`ON DELETE RESTRICT`)
   - **Constraints:** `CHECK (amount > 0)`, `CHECK (status IN ('Unpaid', 'Paid', 'Waived'))`

### Schema Diagram (Tables, Primary Keys, and Foreign Keys)

> **[TODO before exporting PDF: Insert the PNG exported from https://dbdiagram.io/d using `docs/schema.dbml` right here]**

![Schema Diagram](schema_diagram.png)

---

## 4. Database Connectivity and Implementation Details (Tasks 4, 5, 6, 7 & 8)

- **Database Connection (Task 4):** In `src/database.py`, `get_connection()` uses Python's `sqlite3.connect()` to connect to `library.db`, sets `conn.row_factory = sqlite3.Row`, and runs `PRAGMA foreign_keys = ON;`. On first launch, `initialize_database()` automatically runs `sql/01_schema.sql` and `sql/02_sample_data.sql`.
- **`SELECT` Queries (Task 5):** In `src/repositories/catalog_repo.py` and `circulation_repo.py`, we execute multi-table `SELECT ... INNER JOIN` queries (for example joining `books`, `authors`, and `categories`, or joining `loans`, `books`, `members`, and `staff`) and display the rows in formatted tables.
- **Parameterized Queries with User Input (Task 6):** Every query accepting user input uses `?` placeholders instead of string formatting. For example, when searching for books by user keyword in `catalog_repo.search_books()`:
  ```python
  pattern = f"%{keyword.strip()}%"
  cursor.execute( query, (pattern, pattern, pattern, pattern) )
  ```
- **Data Modification — `INSERT`, `UPDATE`, `DELETE` (Task 7):**
  - `INSERT`: Adding a new member (`people_repo.add_member`), adding a new book (`catalog_repo.add_book`), or recording a new loan (`circulation_repo.create_loan_transaction`).
  - `UPDATE`: Updating book copy inventory, updating member status (`people_repo.update_member_status`), and returning a book (`circulation_repo.complete_return_transaction`).
  - `DELETE`: Removing a member by ID (`people_repo.delete_member`).
- **Error Handling and Resource Cleanup (Task 8):** All database calls are wrapped in `try ... except sqlite3.Error ... finally` blocks. If an error occurs during a write operation, `conn.rollback()` is called, custom exceptions (`ForeignKeyConstraintError`, `DuplicateRecordError`, `DatabaseOperationError`) are caught and shown cleanly to the user, and `cursor.close()` / `conn.close()` are always executed in the `finally` block.

---

## 5. Screenshots of Program Execution

### 5.1 Database Connectivity & Main Menu
> **[TODO: Take a screenshot of the terminal right after running `python src/main.py` showing the connection banner (`DB: library.db | PRAGMA foreign_keys: ON`) and the Main Menu.]**

### 5.2 `SELECT` Query Results (Listing Books and Active Loans)
> **[TODO: In the program, select `1` (Catalog Management) -> `1` (List All Books) and take a screenshot of the table. Optionally also screenshot `3` (Circulation) -> `1` (View Active & Overdue Loans).]**

### 5.3 Parameterized Query with User Input (Searching Books)
> **[TODO: In the Main Menu, select `5` (Quick Book Search), type `Database` as input, and take a screenshot showing both your typed input and the matching rows.]**

### 5.4 Modification Operations (`INSERT`, `UPDATE`, and `DELETE` with Error Handling)
> **[TODO: Take 2–3 screenshots showing data modification:]**
> 1. **`INSERT`:** Select `2` (Member & Staff Management) -> `3` (Register a New Library Member), enter a new member, and screenshot the success message.
> 2. **`UPDATE`:** Select `3` (Circulation) -> `4` (Return a Borrowed Book), return an active loan (e.g., Loan ID `1` or `2`), and screenshot the updated status / fine calculation.
> 3. **`DELETE` & Foreign Key Handling:** Select `2` (Member & Staff Management) -> `5` (Delete a Member). Try deleting Member ID `1` (shows the foreign key error handling because Alice has loans), then delete Member ID `8` (Hannah Abbott, who has no loans, succeeds cleanly).

---

## 6. Instructions for Running the Program

1. Ensure **Python 3.10+** is installed.
2. Open a terminal in the project root folder (`library-management-system/`) and install the required packages:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python src/main.py
   ```
   *(Note: The program automatically creates `library.db` and executes `sql/01_schema.sql` and `sql/02_sample_data.sql` on its first run.)*
