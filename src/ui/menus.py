"""
Interactive Modular Menus & User Input Validation using Rich.
Supports instant bilingual switching between English (EN) and Turkish (TR).
"""

from typing import Optional

from rich import box
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from src.config import VALID_MEMBER_STATUSES, VALID_MEMBER_TIERS
from src.exceptions import LibraryError
from src.i18n import get_lang, t, toggle_lang
from src.services import library_service
from src.ui.console_theme import (
    console,
    render_analytics_dashboard,
    render_authors_table,
    render_banner,
    render_books_table,
    render_categories_table,
    render_fines_table,
    render_loans_table,
    render_members_table,
    render_reservations_table,
    render_staff_table,
    show_error,
    show_info,
    show_success,
)


# ============================================================================
# INPUT VALIDATION HELPERS
# ============================================================================

def prompt_required_str(label: str, default: Optional[str] = None) -> str:
    """Prompt the user until a non-empty string is entered."""
    while True:
        val = Prompt.ask(f"[bold cyan]{label}[/bold cyan]", default=default or "").strip()
        if val:
            return val
        err = "Giriş boş bırakılamaz. Lütfen tekrar deneyin." if get_lang() == "tr" else "Input cannot be empty. Please try again."
        show_error(err)


def prompt_positive_int(label: str, allow_cancel: bool = True) -> Optional[int]:
    """Prompt for a positive integer ID, allowing 'c' to cancel."""
    cancel_hint = " [dim](iptal için 'c')[/dim]" if get_lang() == "tr" else " [dim](or 'c' to cancel)[/dim]"
    hint = cancel_hint if allow_cancel else ""
    while True:
        raw = Prompt.ask(f"[bold cyan]{label}[/bold cyan]{hint}").strip()
        if allow_cancel and raw.lower() in ("c", "cancel", "q", "iptal"):
            return None
        try:
            num = int(raw)
            if num > 0:
                return num
            err = "Lütfen 0'dan büyük pozitif bir tam sayı girin." if get_lang() == "tr" else "Please enter a positive integer greater than 0."
            show_error(err)
        except ValueError:
            err = "Lütfen geçerli bir sayısal ID girin." if get_lang() == "tr" else "Please enter a valid numeric ID."
            show_error(err)


# ============================================================================
# SUB-MENU 1: CATALOG MANAGEMENT (BOOKS, AUTHORS, CATEGORIES)
# ============================================================================

def menu_catalog_management() -> None:
    """Interactive sub-menu for books, authors, and categories."""
    while True:
        menu_table = Table(show_header=False, box=box.SIMPLE, padding=(0, 2))
        menu_table.add_column("Key", style="bold bright_cyan", justify="right")
        menu_table.add_column("Operation", style="bold white")
        menu_table.add_column("SQL", style="dim cyan")

        menu_table.add_row("[1]", t("cli_cat_1"), "3-Table INNER JOIN + Subquery")
        menu_table.add_row("[2]", t("cli_cat_2"), "Parameterized LIKE ? Query")
        menu_table.add_row("[3]", t("cli_cat_3"), "Parameterized INSERT + FK Check")
        menu_table.add_row("[4]", t("cli_cat_4"), "Parameterized UPDATE + CHECK")
        menu_table.add_row("[5]", t("cli_cat_5"), "Parameterized DELETE + FK RESTRICT")
        menu_table.add_row("[6]", t("cli_cat_6"), "LEFT JOIN + GROUP BY + INSERT")
        menu_table.add_row("[7]", t("cli_cat_7"), "LEFT JOIN + GROUP BY + UNIQUE")
        menu_table.add_row("[0]", t("cli_back"), "")

        console.print(
            Panel(
                menu_table,
                title=f"[bold bright_white]{t('cli_cat_title')}[/bold bright_white]",
                border_style="bright_blue",
                box=box.ROUNDED,
            )
        )

        prompt_lbl = "Katalog Seçiminiz" if get_lang() == "tr" else "Select Catalog Option"
        choice = Prompt.ask(f"[bold yellow]{prompt_lbl}[/bold yellow]", default="0").strip()
        if choice == "0":
            break

        try:
            if choice == "1":
                render_books_table(library_service.list_all_books())

            elif choice == "2":
                lbl = "Arama kelimesi girin (Başlık, Yazar, ISBN, Kategori)" if get_lang() == "tr" else "Enter search keyword (Title, Author, ISBN, Category)"
                kw = prompt_required_str(lbl)
                results = library_service.search_catalog(kw)
                render_books_table(results, title=f"'{kw}'")

            elif choice == "3":
                render_authors_table(library_service.list_all_authors())
                render_categories_table(library_service.list_all_categories())
                isbn = prompt_required_str("ISBN (e.g., 978-0134685991)")
                title = prompt_required_str(t("col_title"))
                author_id = prompt_positive_int("Author ID / Yazar ID")
                if author_id is None:
                    continue
                category_id = prompt_positive_int("Category ID / Kategori ID")
                if category_id is None:
                    continue
                publisher = prompt_required_str(t("col_publisher"), default="Addison-Wesley")
                pub_year = prompt_positive_int(f"{t('col_year')} (1450-2100)", allow_cancel=False) or 2024
                shelf = prompt_required_str(t("col_shelf"), default="CS-A1")
                copies = prompt_positive_int(f"{t('col_total_copies')} (>= 1)", allow_cancel=False) or 1

                book = library_service.create_book(
                    isbn=isbn,
                    title=title,
                    author_id=author_id,
                    category_id=category_id,
                    publisher=publisher,
                    publication_year=pub_year,
                    shelf_location=shelf,
                    total_copies=copies,
                )
                show_success(f"'{book['title']}' (ID #{book['book_id']}, ISBN {isbn}) -> {copies} copies.")

            elif choice == "4":
                render_books_table(library_service.list_all_books())
                book_id = prompt_positive_int("Book ID / Kitap ID")
                if book_id is None:
                    continue
                new_total = prompt_positive_int(f"{t('col_total_copies')} (>= 1)")
                if new_total is None:
                    continue
                updated = library_service.adjust_book_copies(book_id, new_total)
                show_success(
                    f"#{book_id} ([bold]{updated['title']}[/bold]): "
                    f"{updated['available_copies']} / {updated['total_copies']}."
                )

            elif choice == "5":
                render_books_table(library_service.list_all_books())
                book_id = prompt_positive_int("Book ID / Kitap ID")
                if book_id is None:
                    continue
                deleted = library_service.remove_book(book_id)
                show_success(f"#{book_id} ('{deleted['title']}') deleted / silindi.")

            elif choice == "6":
                render_authors_table(library_service.list_all_authors())
                q = "Yeni Yazar eklemek ister misiniz?" if get_lang() == "tr" else "Would you like to register a new Author?"
                if Confirm.ask(f"[bold cyan]{q}[/bold cyan]", default=False):
                    fname = prompt_required_str(t("dlg_fname"))
                    lname = prompt_required_str(t("dlg_lname"))
                    nat = Prompt.ask(f"[bold cyan]{t('col_nationality')}[/bold cyan]", default="American").strip()
                    byear_raw = Prompt.ask(f"[bold cyan]{t('col_birth_year')}[/bold cyan]", default="").strip()
                    byear = int(byear_raw) if byear_raw.isdigit() else None
                    new_author = library_service.create_author(fname, lname, nat, byear)
                    show_success(f"'{new_author['full_name']}' -> ID #{new_author['author_id']}.")

            elif choice == "7":
                render_categories_table(library_service.list_all_categories())
                q = "Yeni Kategori eklemek ister misiniz?" if get_lang() == "tr" else "Would you like to add a new Category?"
                if Confirm.ask(f"[bold cyan]{q}[/bold cyan]", default=False):
                    cname = prompt_required_str(t("col_category"))
                    desc = prompt_required_str(t("col_description"))
                    new_cat = library_service.create_category(cname, desc)
                    show_success(f"'{new_cat['category_name']}' -> ID #{new_cat['category_id']}.")
            else:
                show_error("0 - 7")
        except LibraryError as exc:
            show_error(str(exc))


# ============================================================================
# SUB-MENU 2: MEMBER & STAFF DIRECTORY
# ============================================================================

def menu_members_and_staff() -> None:
    """Interactive sub-menu for member CRUD, status changes, and staff viewing."""
    while True:
        menu_table = Table(show_header=False, box=box.SIMPLE, padding=(0, 2))
        menu_table.add_column("Key", style="bold bright_cyan", justify="right")
        menu_table.add_column("Operation", style="bold white")
        menu_table.add_column("SQL", style="dim cyan")

        menu_table.add_row("[1]", t("cli_mem_1"), "Correlated Subqueries (Loans & Fines)")
        menu_table.add_row("[2]", t("cli_mem_2"), "Parameterized LIKE ? Query")
        menu_table.add_row("[3]", t("cli_mem_3"), "Parameterized INSERT + UNIQUE Email")
        menu_table.add_row("[4]", t("cli_mem_4"), "Parameterized UPDATE + CHECK")
        menu_table.add_row("[5]", t("cli_mem_5"), "Parameterized DELETE + FK RESTRICT")
        menu_table.add_row("[6]", t("cli_mem_6"), "LEFT JOIN + GROUP BY Loan Count")
        menu_table.add_row("[0]", t("cli_back"), "")

        console.print(
            Panel(
                menu_table,
                title=f"[bold bright_white]{t('cli_mem_title')}[/bold bright_white]",
                border_style="magenta",
                box=box.ROUNDED,
            )
        )

        prompt_lbl = "Üye/Personel Seçiminiz" if get_lang() == "tr" else "Select Member/Staff Option"
        choice = Prompt.ask(f"[bold yellow]{prompt_lbl}[/bold yellow]", default="0").strip()
        if choice == "0":
            break

        try:
            if choice == "1":
                render_members_table(library_service.list_all_members())

            elif choice == "2":
                lbl = "Üye arama kelimesi (Ad, E-posta, Telefon, Tip)" if get_lang() == "tr" else "Enter member search keyword"
                kw = prompt_required_str(lbl)
                render_members_table(library_service.search_members(kw), title=f"'{kw}'")

            elif choice == "3":
                fname = prompt_required_str(t("dlg_fname"))
                lname = prompt_required_str(t("dlg_lname"))
                email = prompt_required_str(t("dlg_email"))
                phone = Prompt.ask(f"[bold cyan]{t('dlg_phone')}[/bold cyan]", default="").strip()
                tier = Prompt.ask(
                    f"[bold cyan]{t('dlg_tier')}[/bold cyan]",
                    choices=list(VALID_MEMBER_TIERS),
                    default="Student",
                )
                created = library_service.register_member(
                    first_name=fname,
                    last_name=lname,
                    email=email,
                    phone=phone or None,
                    membership_tier=tier,
                )
                show_success(f"'{created['full_name']}' ({tier}) -> ID #{created['member_id']}.")
                render_members_table(library_service.list_all_members())

            elif choice == "4":
                render_members_table(library_service.list_all_members())
                member_id = prompt_positive_int("Member ID / Üye ID")
                if member_id is None:
                    continue
                new_status = Prompt.ask(
                    f"[bold cyan]{t('col_status')}[/bold cyan]",
                    choices=list(VALID_MEMBER_STATUSES),
                    default="Active",
                )
                updated = library_service.change_member_status(member_id, new_status)
                show_success(f"#{member_id} ('{updated['full_name']}') -> '{updated['status']}'.")

            elif choice == "5":
                render_members_table(library_service.list_all_members())
                member_id = prompt_positive_int("Member ID / Üye ID")
                if member_id is None:
                    continue
                removed = library_service.remove_member(member_id)
                show_success(f"#{member_id} ('{removed['full_name']}') deleted / silindi.")

            elif choice == "6":
                render_staff_table(library_service.list_all_staff())
            else:
                show_error("0 - 6")
        except LibraryError as exc:
            show_error(str(exc))


# ============================================================================
# SUB-MENU 3: CIRCULATION DESK (LOANS, RETURNS, RESERVATIONS, FINES)
# ============================================================================

def menu_circulation_desk() -> None:
    """Interactive sub-menu for issuing loans, returning books, reservations, and fines."""
    while True:
        menu_table = Table(show_header=False, box=box.SIMPLE, padding=(0, 2))
        menu_table.add_column("Key", style="bold bright_cyan", justify="right")
        menu_table.add_column("Operation", style="bold white")
        menu_table.add_column("SQL", style="dim cyan")

        menu_table.add_row("[1]", t("cli_circ_1"), "4-Table JOIN (loans, books, members, staff)")
        menu_table.add_row("[2]", t("cli_circ_2"), "4-Table JOIN + LEFT JOIN fines")
        menu_table.add_row("[3]", t("cli_circ_3"), "Atomic Multi-Table Transaction")
        menu_table.add_row("[4]", t("cli_circ_4"), "Transactional UPDATE + Fine Calc")
        menu_table.add_row("[5]", t("cli_circ_5"), "3-Table JOIN + Parameterized INSERT")
        menu_table.add_row("[6]", t("cli_circ_6"), "Parameterized UPDATE")
        menu_table.add_row("[7]", t("cli_circ_7"), "3-Table JOIN + Parameterized UPDATE")
        menu_table.add_row("[0]", t("cli_back"), "")

        console.print(
            Panel(
                menu_table,
                title=f"[bold bright_white]{t('cli_circ_title')}[/bold bright_white]",
                border_style="yellow",
                box=box.ROUNDED,
            )
        )

        prompt_lbl = "Ödünç Bankosu Seçiminiz" if get_lang() == "tr" else "Select Circulation Option"
        choice = Prompt.ask(f"[bold yellow]{prompt_lbl}[/bold yellow]", default="0").strip()
        if choice == "0":
            break

        try:
            if choice == "1":
                render_loans_table(library_service.list_loans(active_only=True))

            elif choice == "2":
                render_loans_table(library_service.list_loans(active_only=False))

            elif choice == "3":
                render_books_table(library_service.list_all_books())
                book_id = prompt_positive_int("Book ID / Kitap ID")
                if book_id is None:
                    continue

                render_members_table(library_service.list_all_members())
                member_id = prompt_positive_int("Member ID / Üye ID")
                if member_id is None:
                    continue

                render_staff_table(library_service.list_all_staff())
                staff_id = prompt_positive_int("Staff ID / Personel ID")
                if staff_id is None:
                    continue

                receipt = library_service.borrow_book(book_id, member_id, staff_id)
                show_success(
                    f"Loan #{receipt['loan_id']}: [bold]'{receipt['book_title']}'[/bold] -> "
                    f"[bold]{receipt['member_name']}[/bold] ({receipt['loan_days']}d, "
                    f"Due: [bold yellow]{receipt['due_date']}[/bold yellow])."
                )

            elif choice == "4":
                active_loans = library_service.list_loans(active_only=True)
                render_loans_table(active_loans)
                if not active_loans:
                    continue

                loan_id = prompt_positive_int("Loan ID / Ödünç ID")
                if loan_id is None:
                    continue

                result = library_service.return_borrowed_book(loan_id)
                fine_msg = (
                    f" | Late {result['overdue_days']}d -> Fine #{result['fine_id']}: [bold red]${result['fine_amount']:.2f}[/bold red]"
                    if result["fine_amount"] > 0
                    else " | $0.00"
                )
                show_success(
                    f"Loan #{loan_id} ([bold]'{result['book_title']}'[/bold]) <- {result['member_name']} "
                    f"({result['return_date']}){fine_msg}"
                )

            elif choice == "5":
                render_reservations_table(library_service.list_reservations(active_only=False))
                q = "Yeni Kitap Rezervasyonu oluşturmak ister misiniz?" if get_lang() == "tr" else "Would you like to place a new Book Reservation?"
                if Confirm.ask(f"[bold cyan]{q}[/bold cyan]", default=False):
                    render_books_table(library_service.list_all_books())
                    book_id = prompt_positive_int("Book ID / Kitap ID")
                    if book_id is None:
                        continue
                    render_members_table(library_service.list_all_members())
                    member_id = prompt_positive_int("Member ID / Üye ID")
                    if member_id is None:
                        continue
                    res = library_service.reserve_book(book_id, member_id)
                    show_success(
                        f"Reservation #{res['reservation_id']}: [bold]'{res['book_title']}'[/bold] "
                        f"-> {res['member_name']} ({res['expiry_date']})."
                    )

            elif choice == "6":
                active_res = library_service.list_reservations(active_only=True)
                render_reservations_table(active_res)
                if not active_res:
                    continue
                res_id = prompt_positive_int("Reservation ID / Rez. ID")
                if res_id is None:
                    continue
                library_service.cancel_reservation(res_id)
                show_success(f"Reservation #{res_id} Cancelled / İptal edildi.")

            elif choice == "7":
                render_fines_table(library_service.list_fines(unpaid_only=False))
                unpaid = library_service.list_fines(unpaid_only=True)
                q = "Ödenmemiş bir cezayı tahsil etmek (Paid) veya affetmek (Waived) ister misiniz?" if get_lang() == "tr" else "Settle (Pay or Waive) an Unpaid Fine?"
                if unpaid and Confirm.ask(f"[bold cyan]{q}[/bold cyan]", default=False):
                    fine_id = prompt_positive_int("Fine ID / Ceza ID")
                    if fine_id is None:
                        continue
                    action = Prompt.ask(
                        "[bold cyan]Action / İşlem[/bold cyan]",
                        choices=["Paid", "Waived"],
                        default="Paid",
                    )
                    settled = library_service.pay_or_waive_fine(fine_id, action=action)
                    show_success(
                        f"Fine #{fine_id} (${settled['amount']:.2f} - '{settled['book_title']}') "
                        f"-> [bold]{settled['status']}[/bold] ({settled['paid_date']})."
                    )
            else:
                show_error("0 - 7")
        except LibraryError as exc:
            show_error(str(exc))


# ============================================================================
# MAIN INTERACTIVE MENU LOOP
# ============================================================================

def run_interactive_app() -> None:
    """Initialize the database and run the top-level Rich interactive loop."""
    try:
        db_info = library_service.init_or_reset_system(force_reset=False)
    except LibraryError as exc:
        show_error(str(exc))
        return

    render_banner(db_info)
    show_info(db_info["message"])

    while True:
        try:
            main_table = Table(show_header=False, box=box.SIMPLE, padding=(0, 2))
            main_table.add_column("Option", style="bold bright_cyan", justify="right")
            main_table.add_column("Module", style="bold bright_white")
            main_table.add_column("Description", style="dim white")

            main_table.add_row("[1]", t("cli_opt_1"), t("cli_opt_1_desc"))
            main_table.add_row("[2]", t("cli_opt_2"), t("cli_opt_2_desc"))
            main_table.add_row("[3]", t("cli_opt_3"), t("cli_opt_3_desc"))
            main_table.add_row("[4]", t("cli_opt_4"), t("cli_opt_4_desc"))
            main_table.add_row("[5]", t("cli_opt_5"), t("cli_opt_5_desc"))
            main_table.add_row("[6]", t("cli_opt_6"), t("cli_opt_6_desc"))
            main_table.add_row("[7]", t("cli_opt_7"), t("cli_opt_7_desc"))
            main_table.add_row("[8]", f"[bold yellow]{t('cli_opt_8')}[/bold yellow]", t("cli_opt_8_desc"))
            main_table.add_row("[0]", t("cli_opt_0"), t("cli_opt_0_desc"))

            console.print("\n")
            console.print(
                Panel(
                    main_table,
                    title=f"[bold bright_white]{t('cli_main_title')}[/bold bright_white]",
                    subtitle=f"[dim]{t('cli_main_sub')}[/dim]",
                    border_style="bright_cyan",
                    box=box.DOUBLE,
                )
            )

            choice = Prompt.ask(f"[bold bright_yellow]{t('cli_select_prompt')}[/bold bright_yellow]", default="1").strip()

            if choice == "0":
                show_info(t("cli_goodbye"))
                break
            elif choice == "1":
                menu_catalog_management()
            elif choice == "2":
                menu_members_and_staff()
            elif choice == "3":
                menu_circulation_desk()
            elif choice == "4":
                report = library_service.get_analytics_report()
                render_analytics_dashboard(report)
            elif choice == "5":
                lbl = "Arama kelimesi (Başlık, Yazar, ISBN, Kategori)" if get_lang() == "tr" else "Enter search keyword (Title, Author, ISBN, Category)"
                kw = prompt_required_str(lbl)
                render_books_table(library_service.search_catalog(kw), title=f"'{kw}'")
            elif choice == "6":
                if Confirm.ask(f"[bold red]{t('cli_confirm_reset')}[/bold red]", default=False):
                    info = library_service.init_or_reset_system(force_reset=True)
                    show_success(info["message"])
            elif choice == "7":
                from src.ui.gui_app import run_desktop_gui
                run_desktop_gui()
            elif choice == "8":
                toggle_lang()
                render_banner(db_info)
                show_success(t("status_lang_changed"))
            else:
                show_error("0 - 8")

        except (KeyboardInterrupt, EOFError):
            console.print("\n")
            show_info(t("cli_goodbye"))
            break
        except LibraryError as exc:
            show_error(str(exc))
        except Exception as exc:
            show_error(f"Unexpected error: {exc}")
