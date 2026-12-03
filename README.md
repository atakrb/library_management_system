<div align="center">

# 📚 Library Management System

**Relational Database Design & Python–SQLite Connectivity**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Rich TUI](https://img.shields.io/badge/UI-Rich%20Terminal-8B5CF6?style=for-the-badge)](https://github.com/Textualize/rich)
[![Schema](https://img.shields.io/badge/Schema-8%20Tables%20%7C%203NF-10B981?style=for-the-badge)](#database-schema)
[![Records](https://img.shields.io/badge/Seed%20Data-204%20Records-F59E0B?style=for-the-badge)](#database-schema)

*COMP337 — Database Management Systems (Term Project, Part 1)*  
*European University of Lefke • Faculty of Engineering • Department of Software Engineering*

</div>

---

## 📋 Project Info

| Field | Details |
| :--- | :--- |
| **Course** | COMP337 — Database Management Systems (2026–2027 Fall Semester) |
| **Instructor** | Dr. Ferhun Yorgancıoğlu |
| **Project Phase** | Part 1 — Database Setup & Programming Language Connectivity |
| **Tech Stack** | Python 3 (`sqlite3` DB-API 2.0 + `rich`) & SQLite 3 (`PRAGMA foreign_keys = ON`) |
| **Team Members** | **Ata KARABULUT** (`23121141`) • **Arda SARISAKALOĞLU** (`23121103`) |

---

## ✨ Key Features

- **8-Table 3NF Relational Schema (`204` Seed Records):** Fully normalized schema covering `authors`, `categories`, `books`, `members`, `staff`, `loans`, `reservations`, and `fines`, pre-populated with a diverse Turkish, English, and German catalog and user base.
- **Structured ID Generation & Cascading Updates:**
  - **Members (`YYTNNN`):** Registration year + membership tier (`1=Student`, `2=Researcher`, `3=Faculty`, `4=Guest`) + sequence. Updating a member's role regenerates their ID and propagates it cleanly across `loans`, `reservations`, and `fines` via `ON UPDATE CASCADE`.
  - **Staff (`YYRNNN`):** Hire year + role code (`5=Head Librarian`, `6=Circulation Officer`, `7=Cataloging Specialist`, `8=Archivist`) + sequence.
- **Dual-Role Authentication & Switching:** Startup login with a 3-attempt lockout for the **Library Desk Panel** (`admin`) and **Manager Portal** (`manager`), plus instant role switching via `[S]`.
- **UTF-8 Case-Insensitive Search:** Custom SQLite `LIKE` override supporting Turkish (`İ/ı/Ş/Ğ/Ü/Ö/Ç`), German (`Ä/Ö/Ü/ß`), and English queries without ASCII limitations.
- **Bilingual Terminal Interface (`EN` / `TR`):** Clean `rich` tables, KPI cards, member preview panels before edit/delete, and live language toggling via `[L]`.
- **Safe Parameterized Queries & Atomic Transactions:** 100% `?` placeholder binding against SQL injection, `try / except / finally` error handling, automatic `rollback()` on failure, optional custom due dates (default `+15` days), and both manual and automatic reservation/fine synchronization.

---

## 🗄️ Database Schema

### Entity-Relationship Overview

```mermaid
erDiagram
    authors ||--o{ books : writes
    categories ||--o{ books : classifies
    books ||--o{ loans : "borrowed in"
    books ||--o{ reservations : "reserved in"
    members ||--o{ loans : borrows
    members ||--o{ reservations : places
    members ||--o{ fines : incurs
    staff ||--o{ loans : processes
    loans ||--o| fines : generates

    authors {
        int author_id PK
        text first_name
        text last_name
        text nationality
        int birth_year
    }
    categories {
        int category_id PK
        text category_name UK
        text description
    }
    books {
        int book_id PK
        text isbn UK
        text title
        int author_id FK
        int category_id FK
        text publisher
        int publication_year
        text shelf_location
        int total_copies
        int available_copies
    }
    members {
        int member_id PK "YYTNNN"
        text first_name
        text last_name
        text email UK
        text phone
        text membership_tier
        text membership_date
        text status
    }
    staff {
        int staff_id PK "YYRNNN"
        text first_name
        text last_name
        text email UK
        text role
        text hire_date
    }
    loans {
        int loan_id PK
        int book_id FK
        int member_id FK
        int staff_id FK
        text loan_date
        text due_date
        text return_date
        text status
    }
    reservations {
        int reservation_id PK
        int book_id FK
        int member_id FK
        text reservation_date
        text expiry_date
        text status
    }
    fines {
        int fine_id PK
        int loan_id FK "UNIQUE"
        int member_id FK
        real amount
        text issued_date
        text paid_date
        text status
    }
```

### Seed Dataset Breakdown (`204` Total Records)

| Table | Records | Highlights & Key Constraints |
| :--- | :---: | :--- |
| `authors` | 30 | Turkish, English, and German authors (`PK`, `NOT NULL`, birth year `CHECK`) |
| `categories` | 10 | Fiction, Computer Science, Philosophy, History, Literature, etc. (`UNIQUE` name) |
| `books` | 45 | Multilingual titles with `UNIQUE` ISBN, `CHECK (available_copies <= total_copies)` |
| `members` | 40 | `YYTNNN` IDs, `UNIQUE` email, `CHECK` on tier/status, `ON UPDATE CASCADE` |
| `staff` | 12 | `YYRNNN` IDs across 4 library roles, `UNIQUE` email, `CHECK` on role |
| `loans` | 40 | Borrowed, Returned, and Overdue loans; `ON DELETE RESTRICT` protects history |
| `reservations` | 15 | Active, Fulfilled, Cancelled, and Expired queues with manual & auto sync |
| `fines` | 12 | Unpaid, Paid, and Waived overdue penalties (`$1.50/day`) linked to loans & members |

---

## 🔢 Structured ID Algorithms

<details>
<summary><b>Member IDs (<code>YYTNNN</code>) &amp; Staff IDs (<code>YYRNNN</code>)</b></summary>

#### Member ID Format — `YYTNNN`
- `YY`: Last 2 digits of registration year (e.g., `26` for 2026)
- `T`: Membership tier digit (`1` Student • `2` Researcher • `3` Faculty • `4` Guest)
- `NNN`: Zero-padded sequential number (`001`–`999`)
- *Example:* `261009` → 9th Student registered in 2026.

#### Staff ID Format — `YYRNNN`
- `YY`: Last 2 digits of hire year (e.g., `26` for 2026)
- `R`: Staff role digit (`5` Head Librarian • `6` Circulation Officer • `7` Cataloging Specialist • `8` Archivist)
- `NNN`: Zero-padded sequential number (`001`–`999`)
- *Example:* `256001` → 1st Circulation Officer hired in 2025.

</details>

---

## 🚀 Getting Started

### Prerequisites
- **Python 3.10+** (`python --version`)
- `sqlite3` (included in the Python standard library)

### Installation & Run

```bash
git clone https://github.com/atakrb/library_management_system.git
cd library_management_system
pip install -r requirements.txt
python src/main.py
```

> **Automatic Database Setup:** On first launch, `library.db` is created and seeded automatically from `sql/01_schema.sql` and `sql/02_sample_data.sql` with `PRAGMA foreign_keys = ON`.

### Demo Login Credentials

| Portal | Username | Password | Capabilities |
| :--- | :---: | :---: | :--- |
| **Library Desk Panel** | `admin` | `admin` | Books, Members, Circulation (Checkout/Return), Reservations & Fines |
| **Manager Portal** | `manager` | `manager` | Full Staff CRUD (`YYRNNN` ID generation, Search, Role & Profile updates) |

- Press **`L`** at any menu to toggle between **English** and **Turkish**.
- Press **`S`** at any menu to switch roles and return to the login screen.

---

## 📂 Project Structure

```text
library-management-system/
├── sql/
│   ├── 01_schema.sql          # 8 normalized 3NF tables with PK, FK, UNIQUE, CHECK, indexes
│   └── 02_sample_data.sql     # 204 consistent TR/EN/DE sample records across all 8 tables
├── src/
│   ├── __init__.py
│   ├── database.py            # SQLite connection, PRAGMA foreign_keys=ON, UTF-8 LIKE, auto-init
│   ├── queries.py             # Parameterized SQL queries, transactions, ID generators, error handling
│   ├── lang.py                # Lightweight EN/TR UI dictionary (default: EN)
│   ├── cli.py                 # Rich Library Desk Panel, Manager Portal, and Login screen
│   └── main.py                # Application entry point & role switching loop
├── docs/
│   └── schema.dbml            # DBML schema definition (ER diagram source)
├── requirements.txt           # Single external dependency: rich>=13.7.0
└── README.md
```

---

## ✅ COMP337 Part 1 Requirements Mapping

| Task | Requirement | Implementation |
| :---: | :--- | :--- |
| **Task 1** | Application purpose & core operations | Catalog browsing, member/staff management, loan circulation, reservations & fines |
| **Task 2** | 5+ related tables, PK, FK & constraints | `sql/01_schema.sql` — **8 tables in 3NF**, PK, FK (`RESTRICT` / `CASCADE`), `UNIQUE`, `CHECK`, indexes |
| **Task 3** | Realistic sample dataset | `sql/02_sample_data.sql` — **204 consistent TR/EN/DE records** across all 8 tables |
| **Task 4** | Database connectivity via driver | `src/database.py` — `sqlite3.connect()`, `sqlite3.Row`, `PRAGMA foreign_keys = ON`, UTF-8 `LIKE` |
| **Task 5** | `SELECT` queries & clear output | `src/queries.py` & `src/cli.py` — Multi-table `INNER JOIN` queries displayed in styled `rich` tables |
| **Task 6** | Parameterized user-input queries | `?` placeholder queries across Books, Members, Loans, Staff, Reservations & Fines |
| **Task 7** | `INSERT`, `UPDATE`, `DELETE` operations | Member/Staff CRUD (`YYTNNN`/`YYRNNN`), atomic Checkout/Return, `ON UPDATE CASCADE`, Reservation/Fine sync |
| **Task 8** | Error handling & resource cleanup | `try / except sqlite3.Error / finally` with `rollback()`, `cursor.close()`, and `conn.close()` |
