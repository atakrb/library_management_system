"""
Rich Console Theme, Banner, Styled Tables, Panels, and Status Alerts.
Fully localized for both English (EN) and Turkish (TR) via src/i18n.py.
"""

from typing import Any, Dict, List, Optional

from rich import box
from rich.columns import Columns
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.theme import Theme

from src.i18n import get_lang, t, tr_val

CUSTOM_THEME = Theme(
    {
        "info": "bold cyan",
        "success": "bold green",
        "warning": "bold yellow",
        "danger": "bold red",
        "title": "bold bright_white on blue",
        "muted": "dim white",
    }
)

console = Console(theme=CUSTOM_THEME)

ASCII_BANNER = r"""
  _      _ _                            __  __                                                  _   
 | |    (_) |__  _ __ __ _ _ __ _   _  |  \/  | __ _ _ __   __ _  __ _  ___ _ __ ___   ___ _ __ | |_ 
 | |    | | '_ \| '__/ _` | '__| | | | | |\/| |/ _` | '_ \ / _` |/ _` |/ _ \ '_ ` _ \ / _ \ '_ \| __|
 | |___ | | |_) | | | (_| | |  | |_| | | |  | | (_| | | | | (_| | (_| |  __/ | | | | |  __/ | | | |_ 
 |_____|_|_.__/|_|  \__,_|_|   \__, | |_|  |_|\__,_|_| |_|\__,_|\__, |\___|_| |_| |_|\___|_| |_|\__|
                               |___/                            |___/                               
"""


def render_banner(db_info: Dict[str, Any]) -> None:
    """Display the application header banner and SQLite connection status badge."""
    fk_badge = "[bold green]ON[/bold green]" if db_info.get("foreign_keys_enabled") else "[bold red]OFF[/bold red]"
    lang_badge = "[bold yellow]TR (Türkçe)[/bold yellow]" if get_lang() == "tr" else "[bold cyan]EN (English)[/bold cyan]"
    subtitle = (
        f"[bold cyan]{t('app_subtitle')}[/bold cyan]\n"
        f"[dim]SQLite3 3NF ({db_info.get('table_count', 8)} Tables) | "
        f"DB: {db_info.get('db_name', 'library.db')} | FK: [/dim]{fk_badge} [dim]| Lang: [/dim]{lang_badge}"
    )
    banner_text = Text(ASCII_BANNER.strip("\n"), style="bold bright_cyan")
    console.print(
        Panel(
            banner_text,
            title=f"[bold bright_white]{t('app_title')}[/bold bright_white]",
            subtitle=subtitle,
            border_style="bright_blue",
            box=box.DOUBLE_EDGE,
            padding=(0, 2),
        )
    )


def show_success(message: str, title: Optional[str] = None) -> None:
    """Display a green success notification panel."""
    default_title = "Başarılı" if get_lang() == "tr" else "Success"
    console.print(
        Panel(
            f"[bold green]✔[/bold green] {message}",
            title=f"[bold green]{title or default_title}[/bold green]",
            border_style="green",
            box=box.ROUNDED,
        )
    )


def show_error(message: str, title: Optional[str] = None) -> None:
    """Display a red error or constraint violation alert panel."""
    default_title = "İşlem Engellendi / Hata" if get_lang() == "tr" else "Operation Blocked / Error"
    console.print(
        Panel(
            f"[bold red]✖[/bold red] {message}",
            title=f"[bold red]{title or default_title}[/bold red]",
            border_style="red",
            box=box.ROUNDED,
        )
    )


def show_info(message: str, title: Optional[str] = None) -> None:
    """Display a cyan informational alert panel."""
    default_title = "Bilgi" if get_lang() == "tr" else "Information"
    console.print(
        Panel(
            f"[bold cyan]ℹ[/bold cyan] {message}",
            title=f"[bold cyan]{title or default_title}[/bold cyan]",
            border_style="cyan",
            box=box.ROUNDED,
        )
    )


# ============================================================================
# STYLED RICH TABLE RENDERERS (BILINGUAL EN / TR)
# ============================================================================

def render_books_table(books: List[Dict[str, Any]], title: Optional[str] = None) -> None:
    """Render a Rich table of books joined with author and category details."""
    default_title = "Kütüphane Kitap Kataloğu" if get_lang() == "tr" else "Library Book Catalog"
    resolved_title = title or default_title

    if not books:
        msg = "Eşleşen kitap kaydı bulunamadı." if get_lang() == "tr" else "No matching book records found."
        show_info(msg, title=resolved_title)
        return

    table = Table(
        title=f"[bold bright_cyan]{resolved_title}[/bold bright_cyan] [dim]({len(books)})[/dim]",
        box=box.ROUNDED,
        header_style="bold bright_white on dark_blue",
        show_lines=False,
        row_styles=["none", "dim"],
    )
    table.add_column(t("col_id"), justify="right", style="bold cyan", no_wrap=True)
    table.add_column(t("col_isbn"), style="bright_white", no_wrap=True)
    table.add_column(t("col_title"), style="bold white", max_width=36)
    table.add_column(t("col_author"), style="cyan")
    table.add_column(t("col_category"), style="magenta")
    table.add_column(t("col_publisher"), style="white")
    table.add_column(t("col_year"), justify="center")
    table.add_column(t("col_shelf"), justify="center", style="yellow")
    table.add_column(t("col_avail_total"), justify="center")

    out_label = "Tükendi" if get_lang() == "tr" else "Out"
    for b in books:
        avail = b.get("available_copies", 0)
        total = b.get("total_copies", 0)
        avail_badge = (
            f"[bold green]{avail}[/bold green] / {total}"
            if avail > 0
            else f"[bold red]0 ({out_label})[/bold red] / {total}"
        )
        table.add_row(
            str(b["book_id"]),
            str(b["isbn"]),
            str(b["title"]),
            str(b["author_name"]),
            str(b["category_name"]),
            str(b.get("publisher", "N/A")),
            str(b.get("publication_year", "N/A")),
            str(b.get("shelf_location", "GEN-01")),
            avail_badge,
        )
    console.print(table)


def render_authors_table(authors: List[Dict[str, Any]]) -> None:
    """Render a Rich table of authors and their catalog book counts."""
    title = "Kayıtlı Yazarlar" if get_lang() == "tr" else "Registered Authors"
    table = Table(
        title=f"[bold bright_cyan]{title}[/bold bright_cyan] [dim]({len(authors)})[/dim]",
        box=box.ROUNDED,
        header_style="bold bright_white on dark_blue",
    )
    table.add_column(t("col_id"), justify="right", style="bold cyan")
    table.add_column(t("col_author"), style="bold white")
    table.add_column(t("col_nationality"), style="cyan")
    table.add_column(t("col_birth_year"), justify="center")
    table.add_column(t("col_catalog_books"), justify="right", style="bold green")

    for a in authors:
        table.add_row(
            str(a["author_id"]),
            str(a["full_name"]),
            str(a.get("nationality") or "-"),
            str(a.get("birth_year") or "-"),
            str(a.get("book_count", 0)),
        )
    console.print(table)


def render_categories_table(categories: List[Dict[str, Any]]) -> None:
    """Render a Rich table of book categories and inventory totals."""
    title = "Kitap Kategorileri" if get_lang() == "tr" else "Book Categories"
    table = Table(
        title=f"[bold bright_cyan]{title}[/bold bright_cyan] [dim]({len(categories)})[/dim]",
        box=box.ROUNDED,
        header_style="bold bright_white on dark_blue",
    )
    table.add_column(t("col_id"), justify="right", style="bold cyan")
    table.add_column(t("col_category"), style="bold magenta")
    table.add_column(t("col_description"), style="white")
    table.add_column(t("col_titles"), justify="right", style="bold green")
    table.add_column(t("col_total_copies"), justify="right", style="yellow")

    for c in categories:
        table.add_row(
            str(c["category_id"]),
            str(c["category_name"]),
            str(c.get("description") or ""),
            str(c.get("book_count", 0)),
            str(c.get("total_copies", 0)),
        )
    console.print(table)


def render_members_table(members: List[Dict[str, Any]], title: Optional[str] = None) -> None:
    """Render a Rich table of members with tier, status, loan counts, and unpaid fines."""
    default_title = "Kütüphane Üyeleri" if get_lang() == "tr" else "Library Members"
    resolved_title = title or default_title

    if not members:
        msg = "Eşleşen üye kaydı bulunamadı." if get_lang() == "tr" else "No matching member records found."
        show_info(msg, title=resolved_title)
        return

    table = Table(
        title=f"[bold bright_cyan]{resolved_title}[/bold bright_cyan] [dim]({len(members)})[/dim]",
        box=box.ROUNDED,
        header_style="bold bright_white on dark_blue",
    )
    table.add_column(t("col_id"), justify="right", style="bold cyan")
    table.add_column(t("col_member_name"), style="bold white")
    table.add_column(t("col_email"), style="cyan")
    table.add_column(t("col_phone"), style="white")
    table.add_column(t("col_tier"), justify="center", style="magenta")
    table.add_column(t("col_joined"), justify="center")
    table.add_column(t("col_status"), justify="center")
    table.add_column(t("col_active_total_loans"), justify="center")
    table.add_column(t("col_unpaid_fines"), justify="right")

    for m in members:
        status_raw = m["status"]
        status_disp = tr_val(status_raw)
        status_badge = (
            f"[bold green]{status_disp}[/bold green]"
            if status_raw == "Active"
            else f"[bold red]{status_disp}[/bold red]"
        )
        unpaid = float(m.get("unpaid_fines", 0.0))
        fine_badge = f"[bold red]${unpaid:.2f}[/bold red]" if unpaid > 0 else "[green]$0.00[/green]"
        active_cnt = m.get("active_loans", 0)
        total_cnt = m.get("total_loans", active_cnt)

        table.add_row(
            str(m["member_id"]),
            str(m["full_name"]),
            str(m["email"]),
            str(m.get("phone", "N/A")),
            tr_val(m.get("membership_tier", "Student")),
            str(m.get("membership_date", "")),
            status_badge,
            f"{active_cnt} / {total_cnt}",
            fine_badge,
        )
    console.print(table)


def render_staff_table(staff_list: List[Dict[str, Any]]) -> None:
    """Render a Rich table of library staff members."""
    title = "Kütüphane Personel Rehberi" if get_lang() == "tr" else "Library Staff Directory"
    table = Table(
        title=f"[bold bright_cyan]{title}[/bold bright_cyan] [dim]({len(staff_list)})[/dim]",
        box=box.ROUNDED,
        header_style="bold bright_white on dark_blue",
    )
    table.add_column(t("col_id"), justify="right", style="bold cyan")
    table.add_column(t("col_staff"), style="bold white")
    table.add_column(t("col_email"), style="cyan")
    table.add_column(t("col_role"), style="yellow")
    table.add_column(t("col_hire_date"), justify="center")
    table.add_column(t("col_loans_processed"), justify="right", style="bold green")

    for s in staff_list:
        table.add_row(
            str(s["staff_id"]),
            str(s["full_name"]),
            str(s["email"]),
            tr_val(s["role"]),
            str(s.get("hire_date", "")),
            str(s.get("loans_processed", 0)),
        )
    console.print(table)


def render_loans_table(loans: List[Dict[str, Any]], title: Optional[str] = None) -> None:
    """Render a Rich table of loans across 4 joined tables (loans, books, members, staff)."""
    default_title = "Kitap Ödünç Dolaşımı" if get_lang() == "tr" else "Book Circulation & Loans"
    resolved_title = title or default_title

    if not loans:
        msg = "Ödünç kaydı bulunamadı." if get_lang() == "tr" else "No loan records found."
        show_info(msg, title=resolved_title)
        return

    table = Table(
        title=f"[bold bright_cyan]{resolved_title}[/bold bright_cyan] [dim]({len(loans)})[/dim]",
        box=box.ROUNDED,
        header_style="bold bright_white on dark_blue",
    )
    table.add_column(t("col_loan_id"), justify="right", style="bold cyan")
    table.add_column(t("col_book_title"), style="bold white", max_width=32)
    table.add_column(t("col_borrower"), style="cyan")
    table.add_column(t("col_staff"), style="white")
    table.add_column(t("col_loan_date"), justify="center")
    table.add_column(t("col_due_date"), justify="center")
    table.add_column(t("col_return_date"), justify="center")
    table.add_column(t("col_status"), justify="center")
    table.add_column(t("col_fine"), justify="right")

    for l in loans:
        st = l["status"]
        st_disp = tr_val(st)
        if st == "Overdue":
            status_badge = f"[bold red]{st_disp}[/bold red]"
        elif st == "Borrowed":
            status_badge = f"[bold yellow]{st_disp}[/bold yellow]"
        else:
            status_badge = f"[bold green]{st_disp}[/bold green]"

        fine_amt = float(l.get("fine_amount", 0.0))
        fine_str = f"[bold red]${fine_amt:.2f}[/bold red]" if fine_amt > 0 else "[dim]-[/dim]"

        table.add_row(
            str(l["loan_id"]),
            str(l["book_title"]),
            f"{l['member_name']} (#{l['member_id']})",
            str(l["staff_name"]),
            str(l["loan_date"]),
            str(l["due_date"]),
            str(l.get("return_date") or "-"),
            status_badge,
            fine_str,
        )
    console.print(table)


def render_reservations_table(reservations: List[Dict[str, Any]], title: Optional[str] = None) -> None:
    """Render a Rich table of book reservations."""
    default_title = "Kitap Rezervasyonları" if get_lang() == "tr" else "Book Reservations"
    resolved_title = title or default_title

    if not reservations:
        msg = "Rezervasyon kaydı bulunamadı." if get_lang() == "tr" else "No reservations found."
        show_info(msg, title=resolved_title)
        return

    table = Table(
        title=f"[bold bright_cyan]{resolved_title}[/bold bright_cyan] [dim]({len(reservations)})[/dim]",
        box=box.ROUNDED,
        header_style="bold bright_white on dark_blue",
    )
    table.add_column(t("col_res_id"), justify="right", style="bold cyan")
    table.add_column(t("col_book_title"), style="bold white")
    table.add_column(t("col_avail"), justify="center")
    table.add_column(t("col_member_name"), style="cyan")
    table.add_column(t("col_reserved_on"), justify="center")
    table.add_column(t("col_expires_on"), justify="center")
    table.add_column(t("col_status"), justify="center")

    for r in reservations:
        st = r["status"]
        st_disp = tr_val(st)
        if st == "Active":
            badge = f"[bold yellow]{st_disp}[/bold yellow]"
        elif st == "Fulfilled":
            badge = f"[bold green]{st_disp}[/bold green]"
        else:
            badge = f"[dim]{st_disp}[/dim]"

        table.add_row(
            str(r["reservation_id"]),
            f"{r['book_title']} (#{r['book_id']})",
            str(r.get("available_copies", 0)),
            f"{r['member_name']} (#{r['member_id']})",
            str(r["reservation_date"]),
            str(r["expiry_date"]),
            badge,
        )
    console.print(table)


def render_fines_table(fines: List[Dict[str, Any]], title: Optional[str] = None) -> None:
    """Render a Rich table of member fines."""
    default_title = "Gecikme Cezaları" if get_lang() == "tr" else "Library Fines & Late Fees"
    resolved_title = title or default_title

    if not fines:
        msg = "Ceza kaydı bulunamadı." if get_lang() == "tr" else "No fine records found."
        show_info(msg, title=resolved_title)
        return

    table = Table(
        title=f"[bold bright_cyan]{resolved_title}[/bold bright_cyan] [dim]({len(fines)})[/dim]",
        box=box.ROUNDED,
        header_style="bold bright_white on dark_blue",
    )
    table.add_column(t("col_fine_id"), justify="right", style="bold cyan")
    table.add_column(t("col_loan_id"), justify="right")
    table.add_column(t("col_member_name"), style="bold white")
    table.add_column(t("col_book_title"), style="cyan")
    table.add_column(t("col_amount"), justify="right")
    table.add_column(t("col_issued_date"), justify="center")
    table.add_column(t("col_settled_date"), justify="center")
    table.add_column(t("col_status"), justify="center")

    for f in fines:
        st = f["status"]
        st_disp = tr_val(st)
        if st == "Unpaid":
            badge = f"[bold red]{st_disp}[/bold red]"
            amt_str = f"[bold red]${float(f['amount']):.2f}[/bold red]"
        elif st == "Paid":
            badge = f"[bold green]{st_disp}[/bold green]"
            amt_str = f"[green]${float(f['amount']):.2f}[/green]"
        else:
            badge = f"[bold yellow]{st_disp}[/bold yellow]"
            amt_str = f"[yellow]${float(f['amount']):.2f}[/yellow]"

        table.add_row(
            str(f["fine_id"]),
            f"#{f['loan_id']}",
            f"{f['member_name']} (#{f['member_id']})",
            str(f["book_title"]),
            amt_str,
            str(f["issued_date"]),
            str(f.get("paid_date") or "-"),
            badge,
        )
    console.print(table)


def render_analytics_dashboard(report: Dict[str, Any]) -> None:
    """Render KPI summary cards, top borrowed books, and category distribution tables."""
    kpis = report.get("kpis", {})

    catalog_card = Panel(
        f"[bold white]{t('kpi_inventory_val', titles=kpis.get('total_titles', 0))}[/bold white]\n"
        f"[green]{t('kpi_inventory_sub', avail=kpis.get('available_physical_copies', 0), total=kpis.get('total_physical_copies', 0))}[/green]\n"
        f"[dim]{t('col_author')}: {kpis.get('total_authors', 0)} | {t('col_category')}: {kpis.get('total_categories', 0)}[/dim]",
        title=f"[bold cyan]{t('kpi_inventory_title')}[/bold cyan]",
        border_style="cyan",
        box=box.ROUNDED,
    )

    total_mem = kpis.get("active_members", 0) + kpis.get("suspended_members", 0)
    people_card = Panel(
        f"[bold white]{t('kpi_members_val', total=total_mem)}[/bold white]\n"
        f"[green]{t('kpi_members_sub', active=kpis.get('active_members', 0), suspended=kpis.get('suspended_members', 0))}[/green]\n"
        f"[dim]Staff / Personel: {kpis.get('total_staff', 0)}[/dim]",
        title=f"[bold magenta]{t('kpi_members_title')}[/bold magenta]",
        border_style="magenta",
        box=box.ROUNDED,
    )

    total_active_loans = kpis.get("borrowed_loans", 0) + kpis.get("overdue_loans", 0)
    circulation_card = Panel(
        f"[bold white]{t('kpi_loans_val', total=total_active_loans)}[/bold white]\n"
        f"[yellow]{t('kpi_loans_sub', borrowed=kpis.get('borrowed_loans', 0), overdue=kpis.get('overdue_loans', 0))}[/yellow]\n"
        f"[dim]Returned / İade: {kpis.get('returned_loans', 0)} | Res: {kpis.get('active_reservations', 0)}[/dim]",
        title=f"[bold yellow]{t('kpi_loans_title')}[/bold yellow]",
        border_style="yellow",
        box=box.ROUNDED,
    )

    fines_card = Panel(
        f"[bold red]${float(kpis.get('unpaid_fines_total', 0.0)):.2f}[/bold red]\n"
        f"[green]{t('kpi_fines_sub', collected=float(kpis.get('collected_fines_total', 0.0)))}[/green]\n"
        f"[dim]$1.50 / day[/dim]",
        title=f"[bold green]{t('kpi_fines_title')}[/bold green]",
        border_style="green",
        box=box.ROUNDED,
    )

    console.print("\n")
    console.print(Columns([catalog_card, people_card, circulation_card, fines_card], equal=True, expand=True))

    top_books = report.get("top_books", [])
    if top_books:
        top_table = Table(
            title=f"[bold bright_cyan]{t('dash_top_books')}[/bold bright_cyan]",
            box=box.ROUNDED,
            header_style="bold bright_white on dark_blue",
        )
        top_table.add_column(t("col_id"), justify="right", style="bold cyan")
        top_table.add_column(t("col_title"), style="bold white")
        top_table.add_column(t("col_author"), style="cyan")
        top_table.add_column(t("col_category"), style="magenta")
        top_table.add_column(t("col_loans"), justify="right", style="bold yellow")
        top_table.add_column(t("col_avail_total"), justify="center")

        for b in top_books:
            top_table.add_row(
                str(b["book_id"]),
                str(b["title"]),
                str(b["author_name"]),
                str(b["category_name"]),
                str(b["times_borrowed"]),
                f"{b['available_copies']} / {b['total_copies']}",
            )
        console.print(top_table)

    categories = report.get("categories", [])
    if categories:
        cat_table = Table(
            title=f"[bold bright_cyan]{t('dash_cat_dist')}[/bold bright_cyan]",
            box=box.ROUNDED,
            header_style="bold bright_white on dark_blue",
        )
        cat_table.add_column(t("col_id"), justify="right", style="bold cyan")
        cat_table.add_column(t("col_category"), style="bold magenta")
        cat_table.add_column(t("col_titles"), justify="right")
        cat_table.add_column(t("col_total_copies"), justify="right")
        cat_table.add_column(t("col_avail"), justify="right", style="green")
        cat_table.add_column(t("col_loans"), justify="right", style="bold yellow")

        for c in categories:
            cat_table.add_row(
                str(c["category_id"]),
                str(c["category_name"]),
                str(c["distinct_titles"]),
                str(c["total_copies"]),
                str(c["available_copies"]),
                str(c["total_loans"]),
            )
        console.print(cat_table)
