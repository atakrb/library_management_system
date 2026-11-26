# COMP337 — Library Management System (Dual-Interface: Rich CLI & CustomTkinter Desktop GUI)

A production-grade, layered **Library Management System** built with **Python 3**, **SQLite (`sqlite3`)**, **`rich`** (Part 1 Terminal UI), and **`customtkinter`** (Part 2 Modern Desktop GUI) for the **COMP337 Database Management Systems** term project.

---

## Architectural Highlights (Coordinated Dual-UI on a Single Shared Backend)

```text
                ┌───────────────────────────────────────────┐
                │            SQLite 3 (library.db)          │
                │  8 Normalized 3NF Tables + Foreign Keys   │
                └─────────────────────▲─────────────────────┘
                                      │
                ┌─────────────────────┴─────────────────────┐
                │          src/database.py + sql/           │
                │   PRAGMA foreign_keys = ON & Auto-Init    │
                └─────────────────────▲─────────────────────┘
                                      │
                ┌─────────────────────┴─────────────────────┐
                │             src/repositories/             │
                │  catalog_repo • people_repo • circ_repo   │
                │    (100% Parameterized ? SQL Queries)     │
                └─────────────────────▲─────────────────────┘
                                      │
                ┌─────────────────────┴─────────────────────┐
                │      src/services/library_service.py      │
                │   Business Rules & Atomic Transactions    │
                └──────────▲─────────────────────▲──────────┘
                           │                     │
        ┌──────────────────┴──────┐       ┌──────┴──────────────────┐
        │   Part 1: Terminal UI   │       │   Part 2: Desktop GUI   │
        │  src/ui/menus.py (Rich) │◄─────►│ src/ui/gui_app.py (CTk) │
        └─────────────────────────┘       └─────────────────────────┘
```

- **Real-Time Two-Way Synchronization**: Both the Rich Terminal CLI and the CustomTkinter Desktop GUI call the exact same functions in `src/services/library_service.py` and operate on `library.db`.
- **Automatic Live Watcher in Desktop GUI**: If you have both the Desktop GUI window and a Terminal CLI open at the same time and you add, update, or delete a record in the terminal, the Desktop GUI automatically detects the SQLite change within 2 seconds and refreshes all tables and KPI cards live.

---

## Project Folder Structure

```text
library-management-system/
├── sql/
│   ├── 01_schema.sql              # 8 normalized tables, PKs, FKs, CHECK/UNIQUE constraints
│   └── 02_sample_data.sql         # Rich, realistic seed data for all 8 tables
├── src/
│   ├── __init__.py
│   ├── config.py                  # Paths & business constants (fine rate, loan days, max limit)
│   ├── database.py                # Connection manager, PRAGMA foreign_keys, auto-init & reset
│   ├── exceptions.py              # Custom domain exceptions (ValidationError, BusinessRuleError, etc.)
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── catalog_repo.py        # CRUD & search for books, authors, categories
│   │   ├── people_repo.py         # CRUD & search for members and staff
│   │   └── circulation_repo.py    # Loans, returns, reservations, fines, analytics/stats
│   ├── services/
│   │   ├── __init__.py
│   │   └── library_service.py     # Shared business rules & transactional workflows
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── console_theme.py       # Rich console setup, ASCII banner, styled tables/panels/alerts
│   │   ├── menus.py               # Modular interactive terminal main menu & sub-menus
│   │   ├── gui_components.py      # CustomTkinter dark slate theme, KPI cards, tables & modal dialogs
│   │   └── gui_app.py             # 4-view CustomTkinter Desktop Application with live DB sync watcher
│   ├── main.py                    # Unified entry point (--cli, --gui, --choose)
│   └── gui_main.py                # Direct shortcut entry point for the Desktop GUI
├── docs/
│   ├── schema.dbml                # Complete dbdiagram.io schema matching 01_schema.sql
│   └── REPORT_TEMPLATE.md         # Submission report template covering all criteria
├── requirements.txt               # rich, customtkinter
├── .gitignore                     # __pycache__, *.pyc, library.db, .venv
└── README.md                      # Setup, installation, and run guide
```

---

## Setup & Run Instructions

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Launch in Terminal Mode (Rich CLI)
```bash
python src/main.py
```
*(Tip: Inside the terminal main menu, you can also press **`7`** at any time to pop open the Desktop GUI window!)*

### 3. Launch in Desktop Window Mode (CustomTkinter GUI)
```bash
python src/gui_main.py
# or
python src/main.py --gui
```

### 4. Interactive Mode Selector
```bash
python src/main.py --choose
```
