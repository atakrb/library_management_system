# Athenaeum - Library Management System

A desktop library management application built with **Python 3**, **PySide6 (Qt 6)** and **SQLite 3**. It covers the daily work of a university library: cataloging books, registering readers, issuing and returning loans, handling reservations and late fines, managing staff, and producing summary reports.

Developed for COMP337 Database Management Systems, European University of Lefke, by **Ata Karabulut** (23121141) and **Arda Sarisakaloglu** (23121103).

---

## Features

- **Catalog:** books, authors and categories with live search (title, author, ISBN, category, publisher, shelf), category and stock filters, and full add / edit / delete.
- **Members:** reader registry with tier-coded IDs (`YYTNNN`), suspend / activate, profile cards. Changing a tier issues a new ID and all loans, holds and fines follow automatically.
- **Circulation:** check out with calendar due dates, return with automatic late fines ($1.50 per day), stock updated in a single transaction.
- **Holds & Fines:** place, update, cancel reservations; mark fines paid or waived; one-click overdue synchronization.
- **Staff (manager role):** staff directory with role-coded IDs (`YYRNNN`).
- **Reports:** four summary reports (category inventory, membership and fines, staff workload, most borrowed titles) with charts, query viewer and PDF / CSV export.
- **Interface:** collapsible animated sidebar (`Ctrl+B`), English / Turkish switching (`Ctrl+L`), right-click row actions, keyboard navigation (`Ctrl+1..7`, `F5`).
- **Data safety:** parameterized SQL everywhere, foreign keys enforced, every write runs in a transaction with rollback on error, Turkish and German letters searched case-insensitively.

## Getting Started

Requires Python 3.10 or newer.

```bash
git clone https://github.com/atakrb/library_management_system.git
cd library_management_system
pip install -r requirements.txt
python src/main.py
```

On first launch `library.db` is created and filled with sample data from `sql/`. Use **Restore Default Data** in the sidebar to reset it at any time. A terminal version is also available with `python src/main.py --cli`.

### Default accounts

| Role | Username | Password | Access |
| :--- | :---: | :---: | :--- |
| Circulation Desk | `admin` | `admin` | Overview, catalog, members, loans, holds and fines, reports |
| Manager | `manager` | `manager` | Everything above plus the staff directory |

## Tests

```bash
python -m unittest discover tests -p "test_*.py" -v
```

The suite runs against a temporary database and covers CRUD, ID regeneration, circulation and fines, UTF-8 search, SQL injection resistance, reports, constraint violations, and the GUI (tab navigation, sidebar, language toggle).

## Project Structure

```text
library-management-system/
├── sql/
│   ├── 01_schema.sql        # 8 tables (3NF), constraints, indexes
│   └── 02_sample_data.sql   # 204 sample records
├── src/
│   ├── main.py              # Entry point (GUI by default, --cli for terminal)
│   ├── database.py          # Connections, transactions, Unicode LIKE
│   ├── queries.py           # All SQL operations and reports
│   ├── cli.py, lang.py      # Terminal interface
│   └── gui/                 # PySide6 windows, tabs, theme, fonts
├── tests/
│   └── test_part2_suite.py
├── docs/schema.dbml         # Schema diagram source
├── requirements.txt
└── README.md
```

## Database

| Table | Rows | Purpose |
| :--- | :---: | :--- |
| `authors` | 30 | Book authors |
| `categories` | 10 | Subject groups |
| `books` | 45 | Catalog with stock counts |
| `members` | 40 | Readers (`YYTNNN` IDs) |
| `staff` | 12 | Librarians (`YYRNNN` IDs) |
| `loans` | 40 | Checkouts and returns |
| `reservations` | 15 | Book holds |
| `fines` | 12 | Late fees |

Foreign keys use `ON DELETE RESTRICT` for history-bearing links and `ON UPDATE CASCADE` so regenerated member and staff IDs propagate to dependent tables.
