# Renkli, çok dilli (EN/TR) ve kullanıcı odaklı konsol paneli

from rich import box
from rich.align import Align
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from rich.text import Text

from src import queries
from src.database import DatabaseError, _utf8_fold, initialize_database
from src.lang import get_lang, t, toggle_lang

console = Console()

CREDENTIALS = {
    "admin": ("admin", "admin"),
    "manager": ("manager", "manager"),
}
MAX_LOGIN_ATTEMPTS = 3

STATUS_COLORS = {
    "Active": "bold green",
    "Suspended": "bold red",
    "Borrowed": "bold cyan",
    "Returned": "bold green",
    "Overdue": "bold red",
    "Unpaid": "bold red",
    "Paid": "bold green",
    "Waived": "yellow",
    "Fulfilled": "bold green",
    "Cancelled": "dim",
    "Expired": "dim red",
}


def _status_badge(value: str) -> str:
    # Durum metinlerini aktif dile göre renkli etikete çevir
    color = STATUS_COLORS.get(value)
    if not color:
        return value
    label = t(f"st_{value}")
    return f"[{color}]● {label}[/]"


def _stock_badge(stock: str) -> str:
    # Kitap stok durumunu renklendir
    avail = stock.split("/")[0]
    if avail == "0":
        return f"[bold red]{stock} ({t('out_tag')})[/]"
    return f"[bold green]{stock}[/]"


def _show_alert(title: str, message: str, style: str = "green") -> None:
    # Başarı, uyarı veya hata mesaj kutusu göster
    console.print(Panel(message, title=f"[bold]{title}[/]", border_style=style, box=box.ROUNDED, expand=False))


def _show_table(title: str, columns: list[tuple[str, str, bool]], rows: list[list[str]]) -> None:
    # Sonuçları renkli ve çerçeveli tablo olarak yazdır
    if not rows:
        _show_alert(title, t("no_records"), style="yellow")
        return

    table = Table(
        title=f"[bold cyan]{title}[/] [dim]({len(rows)} {t('records')})[/]",
        box=box.ROUNDED,
        header_style="bold white on #1e3a5f",
        border_style="bright_blue",
        row_styles=["none", "dim"],
        show_lines=False,
    )
    for col_name, justify, no_wrap in columns:
        table.add_column(col_name, justify=justify, no_wrap=no_wrap)

    for row in rows:
        table.add_row(*row)

    console.print()
    console.print(table)


def _read_int(prompt_text: str) -> int:
    # Kullanıcıdan pozitif tam sayı girdi al
    raw = Prompt.ask(f"[bold cyan]{prompt_text}[/]").strip()
    if not raw.isdigit():
        raise ValueError(t("err_positive_int"))
    return int(raw)


def _ask_choice(prompt_text: str, choices: list[str], default: str = "") -> str:
    # UTF-8 büyük-küçük harf duyarsız seçenek okuyucu
    visible = [c for c in choices if c != ""]
    hint = f" [magenta]({'/'.join(visible)})[/]"
    while True:
        raw = Prompt.ask(f"{prompt_text}{hint}", default=default).strip()
        folded = _utf8_fold(raw)
        for opt in choices:
            if _utf8_fold(opt) == folded:
                return opt
        console.print(f"[red]{t('invalid_choice', opts=', '.join(visible))}[/]")


def _render_dashboard(db_info: dict) -> None:
    # Üst başlık, canlı KPI kartları ve kullanıcı panelini çiz
    stats = queries.get_dashboard_stats()
    fk_badge = "[bold green]ON[/]" if db_info["foreign_keys"] else "[bold red]OFF[/]"
    lang_badge = f"[bold magenta]{get_lang().upper()}[/]"

    header = Text.assemble(
        (t("app_title"), "bold white"),
        ("   •   ", "dim"),
        (t("app_subtitle"), "cyan"),
    )
    subtitle = (
        f"SQLite: [bold]{db_info['db_name']}[/]  |  {t('tables')}: [bold]{db_info['table_count']}[/]  |  "
        f"{t('fk')}: {fk_badge}  |  {t('lang_label')}: {lang_badge}"
    )
    console.print()
    console.print(
        Panel(
            Align.center(header),
            subtitle=subtitle,
            border_style="bright_cyan",
            box=box.DOUBLE,
            padding=(0, 2),
        )
    )

    # Canlı özet kartları (4 sütun tek satırda)
    kpi_grid = Table.grid(expand=True, padding=(0, 1))
    for _ in range(4):
        kpi_grid.add_column(ratio=1)

    kpi_grid.add_row(
        Panel(
            f"[bold bright_cyan]{stats['total_titles']}[/] {t('titles')}\n[dim]{stats['available_copies']}/{stats['total_copies']} {t('on_shelf')}[/]",
            title=f"[bold]{t('card_catalog')}[/]",
            border_style="cyan",
            box=box.ROUNDED,
        ),
        Panel(
            f"[bold green]{stats['active_members']}[/] {t('active_word')}\n[dim]{t('members_sub')}[/]",
            title=f"[bold]{t('card_members')}[/]",
            border_style="green",
            box=box.ROUNDED,
        ),
        Panel(
            f"[bold yellow]{stats['active_loans']}[/] {t('out_word')}\n[bold red]{stats['overdue_loans']} {t('overdue_word')}[/]",
            title=f"[bold]{t('card_loans')}[/]",
            border_style="yellow",
            box=box.ROUNDED,
        ),
        Panel(
            f"[bold red]${stats['unpaid_fines']:.2f}[/]\n[dim]{t('unpaid_sub')}[/]",
            title=f"[bold]{t('card_fines')}[/]",
            border_style="red",
            box=box.ROUNDED,
        ),
    )
    console.print(kpi_grid)

    # İki sütunlu sade kullanıcı menüsü
    menu_grid = Table.grid(expand=True, padding=(0, 2))
    menu_grid.add_column(ratio=1)
    menu_grid.add_column(ratio=1)

    left_menu = (
        f"[bold bright_cyan]{t('sec_catalog')}[/]\n"
        f"  [bold cyan][1][/]  {t('m1')}\n"
        f"  [bold cyan][2][/]  {t('m2')}\n"
        f"  [bold cyan][3][/]  {t('m3')}\n"
        f"  [bold cyan][4][/]  {t('m4')}\n"
        f"  [bold cyan][10][/] {t('m10')}"
    )
    right_menu = (
        f"[bold bright_green]{t('sec_manage')}[/]\n"
        f"  [bold green][5][/]  {t('m5')}\n"
        f"  [bold green][6][/]  {t('m6')}\n"
        f"  [bold green][7][/]  {t('m7')}\n"
        f"  [bold yellow][8][/]  {t('m8')}\n"
        f"  [bold red][9][/]  {t('m9')}"
    )
    menu_grid.add_row(left_menu, right_menu)

    console.print(
        Panel(
            menu_grid,
            title=f"[bold white]{t('quick_actions')}[/]",
            subtitle=t("footer"),
            border_style="blue",
            box=box.ROUNDED,
            padding=(1, 2),
        )
    )


def _handle_list_books() -> None:
    # Kitap kataloğunu listele
    rows = queries.list_books()
    data = [
        [
            str(r["book_id"]),
            r["isbn"],
            f"[bold]{r['title']}[/]",
            r["author_name"],
            f"[cyan]{r['category_name']}[/]",
            str(r["publication_year"]),
            _stock_badge(r["stock"]),
        ]
        for r in rows
    ]
    _show_table(
        t("tbl_books"),
        [
            (t("c_id"), "right", True),
            (t("c_isbn"), "left", True),
            (t("c_title"), "left", False),
            (t("c_author"), "left", False),
            (t("c_category"), "left", False),
            (t("c_year"), "center", True),
            (t("c_avail"), "center", True),
        ],
        data,
    )


def _handle_search_books() -> None:
    # Kullanıcı girdisiyle katalogda ara
    keyword = Prompt.ask(f"[bold cyan]{t('p_search')}[/]")
    rows = queries.search_books(keyword)
    data = [
        [
            str(r["book_id"]),
            r["isbn"],
            f"[bold]{r['title']}[/]",
            r["author_name"],
            f"[cyan]{r['category_name']}[/]",
            _stock_badge(r["stock"]),
        ]
        for r in rows
    ]
    _show_table(
        t("tbl_search", kw=keyword.strip()),
        [
            (t("c_id"), "right", True),
            (t("c_isbn"), "left", True),
            (t("c_title"), "left", False),
            (t("c_author"), "left", False),
            (t("c_category"), "left", False),
            (t("c_avail"), "center", True),
        ],
        data,
    )


def _build_filter_title(base_title: str, parts: list[str]) -> str:
    # Aktif arama/filtre bilgisini tablo başlığına ekle
    return f"{base_title} [{' | '.join(parts)}]" if parts else base_title


def _handle_list_members() -> None:
    # Kayıtlı üyeleri listele ve satır içi arama/filtreleme sun
    keyword, tier, status = "", "All", "All"
    while True:
        rows = queries.search_members(keyword, tier, status)
        data = [
            [
                str(r["member_id"]),
                f"[bold]{r['full_name']}[/]",
                r["email"],
                f"[magenta]{r['membership_tier']}[/]",
                _status_badge(r["status"]),
            ]
            for r in rows
        ]
        filters = [x for x in (f"'{keyword}'" if keyword else "", tier if tier != "All" else "", status if status != "All" else "") if x]
        _show_table(
            _build_filter_title(t("tbl_members"), filters),
            [
                (t("c_id"), "right", True),
                (t("c_name"), "left", False),
                (t("c_email"), "left", False),
                (t("c_tier"), "center", True),
                (t("c_status"), "center", True),
            ],
            data,
        )
        console.print(t("filter_bar"))
        cmd = _utf8_fold(Prompt.ask(f"[bold cyan]{t('filter_prompt')}[/]", default="").strip())
        if cmd == "s":
            keyword = Prompt.ask(f"  [cyan]{t('p_member_kw')}[/]", default="").strip()
            tier = _ask_choice(
                f"  [cyan]{t('p_filter_tier')}[/]",
                ["All", "Student", "Researcher", "Faculty", "Guest"],
                default="All",
            )
            status = _ask_choice(
                f"  [cyan]{t('p_filter_status')}[/]",
                ["All", "Active", "Suspended"],
                default="All",
            )
        elif cmd == "r":
            keyword, tier, status = "", "All", "All"
        else:
            break


def _handle_list_loans() -> None:
    # Önce ödünç durumunu sor, seçilen duruma göre listele ve arama sun
    keyword = ""
    status = _ask_choice(
        f"\n[bold cyan]{t('p_filter_status')}[/]",
        ["All", "Borrowed", "Overdue", "Returned"],
        default="All",
    )
    while True:
        rows = queries.search_loans(keyword, status)
        data = [
            [
                str(r["loan_id"]),
                f"[bold]{r['book_title']}[/]",
                r["member_name"],
                r["staff_name"],
                r["loan_date"],
                r["due_date"],
                r["return_date"],
                _status_badge(r["status"]),
            ]
            for r in rows
        ]
        filters = [x for x in (f"'{keyword}'" if keyword else "", status if status != "All" else "") if x]
        _show_table(
            _build_filter_title(t("tbl_loans"), filters),
            [
                (t("c_id"), "right", True),
                (t("c_book"), "left", False),
                (t("c_member"), "left", False),
                (t("c_staff"), "left", False),
                (t("c_borrowed"), "center", True),
                (t("c_due"), "center", True),
                (t("c_returned"), "center", True),
                (t("c_status"), "center", True),
            ],
            data,
        )
        console.print(t("filter_bar"))
        cmd = _utf8_fold(Prompt.ask(f"[bold cyan]{t('filter_prompt')}[/]", default="").strip())
        if cmd == "s":
            keyword = Prompt.ask(f"  [cyan]{t('p_loan_kw')}[/]", default="").strip()
            status = _ask_choice(
                f"  [cyan]{t('p_filter_status')}[/]",
                ["All", "Borrowed", "Overdue", "Returned"],
                default=status,
            )
        elif cmd == "r":
            keyword, status = "", "All"
        else:
            break


def _handle_add_member() -> None:
    # Yeni üye kaydı oluştur
    console.print(f"\n[bold green]{t('h_add_member')}[/]")
    first_name = Prompt.ask(f"  [cyan]{t('p_fname')}[/]")
    last_name = Prompt.ask(f"  [cyan]{t('p_lname')}[/]")
    email = Prompt.ask(f"  [cyan]{t('p_email')}[/]")
    phone = Prompt.ask(f"  [cyan]{t('p_phone')}[/]", default="")
    tier = _ask_choice(f"  [cyan]{t('p_tier')}[/]", ["Student", "Researcher", "Faculty", "Guest"], default="Student")
    new_id = queries.add_member(first_name, last_name, email, phone, tier)
    full_name = f"{first_name.strip()} {last_name.strip()}"
    _show_alert(t("ok_member_t"), t("ok_member_m", name=full_name, id=new_id))


def _handle_borrow_book() -> None:
    # Kitap ödünç verme işlemi yap (son iade isteğe bağlı veya otomatik 15 gün)
    console.print(f"\n[bold green]{t('h_borrow')}[/]")
    book_id = _read_int(f"  {t('p_book_id')}")
    member_id = _read_int(f"  {t('p_member_id')}")
    staff_id = _read_int(f"  {t('p_staff_id')}")
    custom_due = Prompt.ask(f"  [cyan]{t('p_due_opt')}[/]", default="")
    res = queries.borrow_book(book_id, member_id, staff_id, custom_due)
    _show_alert(
        t("ok_borrow_t"),
        t(
            "ok_borrow_m",
            loan_id=res["loan_id"],
            member=res["member_name"],
            book=res["book_title"],
            start=res["loan_date"],
            due=res["due_date"],
        ),
    )


def _handle_return_book() -> None:
    # Ödünç alınan kitabı iade al
    console.print(f"\n[bold green]{t('h_return')}[/]")
    loan_id = _read_int(f"  {t('p_loan_id')}")
    res = queries.return_book(loan_id)
    fee = t("fee_late", amt=res["fine_amount"], days=res["overdue_days"]) if res["fine_amount"] > 0 else t("fee_ontime")
    _show_alert(
        t("ok_return_t"),
        t("ok_return_m", loan_id=res["loan_id"], book=res["book_title"], ret=res["return_date"], fee=fee),
    )


def _show_member_card(member: dict) -> None:
    # İşlem öncesi üyenin mevcut bilgilerini kart halinde göster
    info_text = (
        f"[bold cyan]{t('c_id')}:[/] {member['member_id']}   •   "
        f"[bold cyan]{t('c_name')}:[/] [bold]{member['full_name']}[/]\n"
        f"[bold cyan]{t('c_email')}:[/] {member['email']}   •   "
        f"[bold cyan]{t('lbl_phone')}:[/] {member['phone']}\n"
        f"[bold cyan]{t('c_tier')}:[/] [magenta]{member['membership_tier']}[/]   •   "
        f"[bold cyan]{t('lbl_joined')}:[/] {member['membership_date']}   •   "
        f"[bold cyan]{t('c_status')}:[/] {_status_badge(member['status'])}"
    )
    console.print(Panel(info_text, title=f"[bold]{t('member_card_t')}[/]", border_style="cyan", box=box.ROUNDED, expand=False))


def _handle_update_member_status() -> None:
    # Önce üye bilgilerini göster, sonra tüm alanları güncelle (tür değişirse ID otomatik yenilenir)
    console.print(f"\n[bold yellow]{t('h_status')}[/]")
    member_id = _read_int(f"  {t('p_member_id')}")
    member = queries.get_member_by_id(member_id)
    if member is None:
        _show_alert(t("not_found_t"), t("not_found_m", id=member_id), style="yellow")
        return

    _show_member_card(member)
    first_name = Prompt.ask(f"  [cyan]{t('p_opt_fname')}[/]", default="")
    last_name = Prompt.ask(f"  [cyan]{t('p_opt_lname')}[/]", default="")
    email = Prompt.ask(f"  [cyan]{t('p_opt_email')}[/]", default="")
    phone = Prompt.ask(f"  [cyan]{t('p_opt_phone')}[/]", default="")
    new_tier = _ask_choice(
        f"  [cyan]{t('p_opt_tier')}[/]",
        ["", *queries.VALID_TIERS],
        default="",
    )
    new_status = _ask_choice(
        f"  [cyan]{t('p_new_status')}[/]",
        ["", "Active", "Suspended"],
        default="",
    )

    updated = queries.update_member(member_id, first_name, last_name, email, phone, new_tier, new_status)
    _show_member_card(updated)
    msg = t("ok_status_m", id=updated["member_id"], badge=_status_badge(updated["status"]))
    if updated["id_changed"]:
        msg = f"{msg}\n{t('ok_id_cascade', old=updated['old_member_id'], new=updated['member_id'])}"
    _show_alert(t("ok_status_t"), msg)


def _handle_delete_member() -> None:
    # Önce üye bilgilerini göster ve onay alarak sil
    console.print(f"\n[bold red]{t('h_delete')}[/]")
    member_id = _read_int(f"  {t('p_del_id')}")
    member = queries.get_member_by_id(member_id)
    if member is None:
        _show_alert(t("not_found_t"), t("not_found_m", id=member_id), style="yellow")
        return

    _show_member_card(member)
    confirm = _ask_choice(f"  [bold red]{t('p_confirm_del')}[/]", ["y", "n"], default="n")
    if confirm != "y":
        _show_alert(t("cancel_t"), t("del_cancel_m"), style="yellow")
        return

    queries.delete_member(member_id)
    _show_alert(t("ok_del_t"), t("ok_del_m", id=member_id))


def _handle_reservations_and_fines() -> None:
    # Rezervasyon ve cezaları listele, ara, manuel veya otomatik güncelle
    keyword, res_status, fine_status = "", "All", "All"
    while True:
        res_rows = [
            [str(r["reservation_id"]), f"[bold]{r['book_title']}[/]", r["member_name"], r["reservation_date"], r["expiry_date"], _status_badge(r["status"])]
            for r in queries.search_reservations(keyword, res_status)
        ]
        res_filters = [x for x in (f"'{keyword}'" if keyword else "", res_status if res_status != "All" else "") if x]
        _show_table(
            _build_filter_title(t("tbl_res"), res_filters),
            [
                (t("c_id"), "right", True),
                (t("c_book"), "left", False),
                (t("c_member"), "left", False),
                (t("c_reserved"), "center", True),
                (t("c_expires"), "center", True),
                (t("c_status"), "center", True),
            ],
            res_rows,
        )

        fine_rows = [
            [str(f["fine_id"]), f"#{f['loan_id']}", f["member_name"], f["book_title"], f"[bold]${f['amount']:.2f}[/]", f["issued_date"], _status_badge(f["status"])]
            for f in queries.search_fines(keyword, fine_status)
        ]
        fine_filters = [x for x in (f"'{keyword}'" if keyword else "", fine_status if fine_status != "All" else "") if x]
        _show_table(
            _build_filter_title(t("tbl_fines"), fine_filters),
            [
                (t("c_id"), "right", True),
                (t("c_loan"), "center", True),
                (t("c_member"), "left", False),
                (t("c_book"), "left", False),
                (t("c_amount"), "right", True),
                (t("c_issued"), "center", True),
                (t("c_status"), "center", True),
            ],
            fine_rows,
        )

        console.print(t("rf_bar"))
        cmd = _utf8_fold(Prompt.ask(f"[bold cyan]{t('rf_prompt')}[/]", default="").strip())

        if cmd == "s":
            keyword = Prompt.ask(f"  [cyan]{t('p_rf_kw')}[/]", default="").strip()
            res_status = _ask_choice(
                f"  [cyan]{t('p_res_status')}[/]",
                ["All", *queries.VALID_RESERVATION_STATUSES],
                default="All",
            )
            fine_status = _ask_choice(
                f"  [cyan]{t('p_fine_status')}[/]",
                ["All", *queries.VALID_FINE_STATUSES],
                default="All",
            )
        elif cmd == "r":
            keyword, res_status, fine_status = "", "All", "All"
        elif cmd == "a":
            summary = queries.auto_sync_reservations_and_fines()
            _show_alert(
                t("ok_sync_t"),
                t("ok_sync_m", exp=summary["expired_reservations"], ovd=summary["overdue_marked"], fines=summary["fines_synced"]),
            )
        elif cmd == "1":
            try:
                console.print(f"\n[bold yellow]{t('h_edit_res')}[/]")
                rid = _read_int(f"  {t('p_res_id')}")
                new_st = _ask_choice(
                    f"  [cyan]{t('p_new_res_st')}[/]",
                    ["", *queries.VALID_RESERVATION_STATUSES],
                    default="",
                )
                new_exp = Prompt.ask(f"  [cyan]{t('p_new_exp')}[/]", default="")
                upd = queries.update_reservation_manual(rid, new_st, new_exp)
                if upd:
                    _show_alert(t("ok_res_t"), t("ok_res_m", id=upd["reservation_id"], badge=_status_badge(upd["status"]), exp=upd["expiry_date"]))
                else:
                    _show_alert(t("not_found_t"), t("res_not_found", id=rid), style="yellow")
            except (ValueError, DatabaseError) as err:
                _show_alert(t("blocked_title"), str(err), style="red")
        elif cmd == "2":
            try:
                console.print(f"\n[bold yellow]{t('h_edit_fine')}[/]")
                fid = _read_int(f"  {t('p_fine_id')}")
                new_st = _ask_choice(
                    f"  [cyan]{t('p_new_fine_st')}[/]",
                    ["", *queries.VALID_FINE_STATUSES],
                    default="",
                )
                new_amt = Prompt.ask(f"  [cyan]{t('p_new_amt')}[/]", default="")
                upd = queries.update_fine_manual(fid, new_st, new_amt)
                if upd:
                    _show_alert(t("ok_fine_t"), t("ok_fine_m", id=upd["fine_id"], badge=_status_badge(upd["status"]), amt=upd["amount"], paid=upd["paid_date"]))
                else:
                    _show_alert(t("not_found_t"), t("fine_not_found", id=fid), style="yellow")
            except (ValueError, DatabaseError) as err:
                _show_alert(t("blocked_title"), str(err), style="red")
        else:
            break


def _handle_reset_db() -> None:
    # Veritabanını başlangıç verilerine sıfırla
    confirm = _ask_choice(f"[bold yellow]{t('p_reset')}[/]", ["y", "n"], default="n")
    if confirm == "y":
        info = initialize_database(force_reset=True)
        _show_alert(t("ok_reset_t"), t("ok_reset_m", db=info["db_name"], cnt=info["table_count"]))
    else:
        _show_alert(t("cancel_t"), t("cancel_m"), style="yellow")


ACTIONS = {
    "1": _handle_list_books,
    "2": _handle_search_books,
    "3": _handle_list_members,
    "4": _handle_list_loans,
    "5": _handle_add_member,
    "6": _handle_borrow_book,
    "7": _handle_return_book,
    "8": _handle_update_member_status,
    "9": _handle_delete_member,
    "10": _handle_reservations_and_fines,
    "11": _handle_reset_db,
}


def authenticate() -> str | None:
    # Kullanıcı giriş ekranı (admin/admin veya manager/manager, en fazla 3 deneme)
    if console.is_terminal:
        console.clear()

    header = Text.assemble(
        (t("app_title"), "bold white"),
        ("   •   ", "dim"),
        (t("login_title"), "cyan"),
    )
    console.print()
    console.print(
        Panel(
            Align.center(header),
            subtitle=f"[dim]{t('login_sub')}[/]",
            border_style="bright_cyan",
            box=box.DOUBLE,
            padding=(1, 2),
        )
    )

    for attempt in range(1, MAX_LOGIN_ATTEMPTS + 1):
        username = _utf8_fold(Prompt.ask(f"  [bold cyan]{t('p_user')}[/]").strip())
        password = _utf8_fold(Prompt.ask(f"  [bold cyan]{t('p_pass')}[/]", password=True).strip())

        expected = CREDENTIALS.get(username)
        if expected and password == expected[0]:
            _show_alert(t("login_ok_t"), t("login_ok_m", user=username), style="green")
            return expected[1]

        remaining = MAX_LOGIN_ATTEMPTS - attempt
        if remaining > 0:
            _show_alert(
                t("login_fail_t"),
                t("login_fail_m", left=remaining, total=MAX_LOGIN_ATTEMPTS),
                style="yellow",
            )
        else:
            _show_alert(
                t("login_lock_t"),
                t("login_lock_m", total=MAX_LOGIN_ATTEMPTS),
                style="red",
            )

    return None


# --- MANAGER PANELİ (PERSONEL YÖNETİMİ) ---

def _render_manager_dashboard(db_info: dict) -> None:
    # Manager üst başlığı, KPI kartları ve personel yönetim menüsü
    stats = queries.get_manager_stats()
    fk_badge = "[bold green]ON[/]" if db_info["foreign_keys"] else "[bold red]OFF[/]"
    lang_badge = f"[bold magenta]{get_lang().upper()}[/]"

    header = Text.assemble(
        (t("mgr_title"), "bold yellow"),
        ("   •   ", "dim"),
        (t("mgr_sub"), "magenta"),
    )
    subtitle = (
        f"SQLite: [bold]{db_info['db_name']}[/]  |  {t('tables')}: [bold]{db_info['table_count']}[/]  |  "
        f"{t('fk')}: {fk_badge}  |  {t('lang_label')}: {lang_badge}"
    )
    console.print()
    console.print(
        Panel(
            Align.center(header),
            subtitle=subtitle,
            border_style="yellow",
            box=box.DOUBLE,
            padding=(0, 2),
        )
    )

    kpi_grid = Table.grid(expand=True, padding=(0, 1))
    for _ in range(4):
        kpi_grid.add_column(ratio=1)

    kpi_grid.add_row(
        Panel(
            f"[bold yellow]{stats['total_staff']}[/]\n[dim]{t('mgr_staff_sub')}[/]",
            title=f"[bold]{t('mgr_card_staff')}[/]",
            border_style="yellow",
            box=box.ROUNDED,
        ),
        Panel(
            f"[bold magenta]{stats['active_roles']}/4[/]\n[dim]{t('mgr_roles_sub')}[/]",
            title=f"[bold]{t('mgr_card_roles')}[/]",
            border_style="magenta",
            box=box.ROUNDED,
        ),
        Panel(
            f"[bold cyan]{stats['total_loans_handled']}[/]\n[dim]{t('mgr_loans_sub')}[/]",
            title=f"[bold]{t('mgr_card_loans')}[/]",
            border_style="cyan",
            box=box.ROUNDED,
        ),
        Panel(
            f"[bold green]{stats['total_members']}[/]\n[dim]{t('mgr_members_sub')}[/]",
            title=f"[bold]{t('mgr_card_members')}[/]",
            border_style="green",
            box=box.ROUNDED,
        ),
    )
    console.print(kpi_grid)

    menu_body = (
        f"[bold yellow]{t('mgr_sec')}[/]\n"
        f"  [bold cyan][1][/]  {t('mgr_m1')}\n"
        f"  [bold green][2][/]  {t('mgr_m2')}\n"
        f"  [bold yellow][3][/]  {t('mgr_m3')}\n"
        f"  [bold red][4][/]  {t('mgr_m4')}"
    )
    console.print(
        Panel(
            menu_body,
            title=f"[bold white]{t('quick_actions')}[/]",
            subtitle=t("mgr_footer"),
            border_style="magenta",
            box=box.ROUNDED,
            padding=(1, 2),
        )
    )


def _handle_list_staff() -> None:
    # Personelleri listele ve satır içi arama/filtreleme sun
    keyword, role = "", "All"
    while True:
        rows = queries.search_staff(keyword, role)
        data = [
            [
                str(r["staff_id"]),
                f"[bold]{r['full_name']}[/]",
                r["email"],
                f"[magenta]{r['role']}[/]",
                r["hire_date"],
            ]
            for r in rows
        ]
        filters = [x for x in (f"'{keyword}'" if keyword else "", role if role != "All" else "") if x]
        _show_table(
            _build_filter_title(t("tbl_staff"), filters),
            [
                (t("c_id"), "right", True),
                (t("c_name"), "left", False),
                (t("c_email"), "left", False),
                (t("c_role"), "left", False),
                (t("c_hire"), "center", True),
            ],
            data,
        )
        console.print(t("filter_bar"))
        cmd = _utf8_fold(Prompt.ask(f"[bold cyan]{t('filter_prompt')}[/]", default="").strip())
        if cmd == "s":
            keyword = Prompt.ask(f"  [cyan]{t('p_staff_kw')}[/]", default="").strip()
            role = _ask_choice(
                f"  [cyan]{t('p_filter_role')}[/]",
                ["All", *queries.VALID_STAFF_ROLES],
                default="All",
            )
        elif cmd == "r":
            keyword, role = "", "All"
        else:
            break


def _handle_add_staff() -> None:
    # Yeni personel ekle (YYRNNN özel ID atanır)
    console.print(f"\n[bold green]{t('h_add_staff')}[/]")
    first_name = Prompt.ask(f"  [cyan]{t('p_fname')}[/]")
    last_name = Prompt.ask(f"  [cyan]{t('p_lname')}[/]")
    email = Prompt.ask(f"  [cyan]{t('p_email')}[/]")
    role = _ask_choice(
        f"  [cyan]{t('p_role')}[/]",
        list(queries.VALID_STAFF_ROLES),
        default="Circulation Officer",
    )
    new_id = queries.add_staff(first_name, last_name, email, role)
    full_name = f"{first_name.strip()} {last_name.strip()}"
    _show_alert(t("ok_staff_add_t"), t("ok_staff_add_m", name=full_name, role=role, id=new_id))


def _handle_update_staff() -> None:
    # Personel ad, e-posta veya görev bilgisini güncelle
    console.print(f"\n[bold yellow]{t('h_upd_staff')}[/]")
    staff_id = _read_int(f"  {t('p_upd_staff_id')}")
    first_name = Prompt.ask(f"  [cyan]{t('p_opt_fname')}[/]", default="")
    last_name = Prompt.ask(f"  [cyan]{t('p_opt_lname')}[/]", default="")
    email = Prompt.ask(f"  [cyan]{t('p_opt_email')}[/]", default="")
    role = _ask_choice(
        f"  [cyan]{t('p_opt_role')}[/]",
        ["", *queries.VALID_STAFF_ROLES],
        default="",
    )
    updated = queries.update_staff(staff_id, first_name, last_name, email, role)
    if updated:
        _show_alert(
            t("ok_staff_upd_t"),
            t("ok_staff_upd_m", id=updated["staff_id"], name=updated["full_name"], role=updated["role"], email=updated["email"]),
        )
    else:
        _show_alert(t("not_found_t"), t("staff_not_found_m", id=staff_id), style="yellow")


def _handle_delete_staff() -> None:
    # Personel kaydını sil
    console.print(f"\n[bold red]{t('h_del_staff')}[/]")
    staff_id = _read_int(f"  {t('p_del_staff_id')}")
    if queries.delete_staff(staff_id):
        _show_alert(t("ok_staff_del_t"), t("ok_staff_del_m", id=staff_id))
    else:
        _show_alert(t("not_found_t"), t("staff_not_found_m", id=staff_id), style="yellow")


MANAGER_ACTIONS = {
    "1": _handle_list_staff,
    "2": _handle_add_staff,
    "3": _handle_update_staff,
    "4": _handle_delete_staff,
}


def run_manager_cli(db_info: dict) -> str:
    # Manager personel yönetim panelini çalıştır
    while True:
        if console.is_terminal:
            console.clear()
        _render_manager_dashboard(db_info)
        choice = _utf8_fold(Prompt.ask(f"[bold yellow]{t('choose_action')}[/]", default="0").strip())

        if choice == "0":
            console.print(f"\n[bold yellow]{t('signed_out')}[/]\n")
            return "exit"

        if choice == "s":
            console.print(f"\n[bold cyan]{t('switching_role')}[/]")
            return "switch"

        if choice == "l":
            toggle_lang()
            continue

        action = MANAGER_ACTIONS.get(choice)
        if action is None:
            _show_alert(t("invalid_title"), t("mgr_invalid"), style="red")
        else:
            try:
                action()
            except (ValueError, DatabaseError) as err:
                _show_alert(t("blocked_title"), str(err), style="red")

        if console.is_terminal and choice != "1":
            console.input(f"\n[dim]{t('press_enter')}[/]")


def run_cli(db_info: dict) -> str:
    # Etkileşimli kullanıcı panelini çalıştır
    while True:
        if console.is_terminal:
            console.clear()
        _render_dashboard(db_info)
        choice = _utf8_fold(Prompt.ask(f"[bold bright_cyan]{t('choose_action')}[/]", default="0").strip())

        if choice == "0":
            console.print(f"\n[bold cyan]{t('signed_out')}[/]\n")
            return "exit"

        if choice == "s":
            console.print(f"\n[bold cyan]{t('switching_role')}[/]")
            return "switch"

        # Tek tuşla EN / TR dil geçişi yap
        if choice == "l":
            toggle_lang()
            continue

        action = ACTIONS.get(choice)
        if action is None:
            _show_alert(t("invalid_title"), t("invalid_msg"), style="red")
        else:
            try:
                action()
            except (ValueError, DatabaseError) as err:
                _show_alert(t("blocked_title"), str(err), style="red")

        if console.is_terminal and choice not in ("3", "4", "10"):
            console.input(f"\n[dim]{t('press_enter')}[/]")
