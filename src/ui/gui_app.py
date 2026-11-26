"""
Modern CustomTkinter Desktop GUI Application (gui_app.py) with Instant TR/EN Toggle.
Shares the exact same backend (`library_service.py`), SQLite database (`library.db`),
and language preference (`.settings.json`) as the Rich Terminal CLI (`menus.py`).
"""

from tkinter import messagebox, simpledialog
from typing import Any, Dict

import customtkinter as ctk

from src.config import DB_PATH
from src.exceptions import LibraryError
from src.i18n import SETTINGS_PATH, get_lang, t, toggle_lang, tr_val
from src.services import library_service
from src.ui.gui_components import (
    PALETTE,
    AddBookDialog,
    IssueLoanDialog,
    KPICard,
    RegisterMemberDialog,
    StyledDataTable,
    apply_treeview_dark_style,
)


class LibraryDesktopApp(ctk.CTk):
    """
    Main Desktop Application Window for COMP337 Library Management System.
    Features instant Turkish (TR) / English (EN) runtime switching, persistent
    left sidebar navigation, and real-time CLI <-> GUI database synchronization.
    """

    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.db_info = library_service.init_or_reset_system(force_reset=False)
        self._last_db_mtime: float = self._get_db_mtime()
        self._last_settings_mtime: float = self._get_settings_mtime()

        self.title(t("window_title"))
        self.geometry("1380x830")
        self.minsize(1180, 720)
        self.configure(fg_color=PALETTE["bg_root"])

        apply_treeview_dark_style()

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_container()

        self.show_view("dashboard")

        # Background polling for external CLI changes to library.db or .settings.json
        self.after(2000, self._check_external_db_changes)

    # ========================================================================
    # REAL-TIME CLI <-> GUI DATABASE & LANGUAGE SYNCHRONIZATION WATCHER
    # ========================================================================

    def _get_db_mtime(self) -> float:
        try:
            return DB_PATH.stat().st_mtime if DB_PATH.exists() else 0.0
        except OSError:
            return 0.0

    def _get_settings_mtime(self) -> float:
        try:
            return SETTINGS_PATH.stat().st_mtime if SETTINGS_PATH.exists() else 0.0
        except OSError:
            return 0.0

    def _mark_local_db_change(self) -> None:
        self.refresh_all_views()
        self._last_db_mtime = self._get_db_mtime()

    def _check_external_db_changes(self) -> None:
        """
        Poll library.db and .settings.json every 2 seconds.
        If data or language is changed in the Terminal CLI, update the GUI live!
        """
        current_db_mtime = self._get_db_mtime()
        current_set_mtime = self._get_settings_mtime()

        if current_db_mtime > self._last_db_mtime or current_set_mtime > self._last_settings_mtime:
            self._last_db_mtime = current_db_mtime
            self._last_settings_mtime = current_set_mtime
            self.apply_language()
            self.refresh_all_views()
            self.set_status(t("status_live_sync"), color=PALETTE["accent"])
        self.after(2000, self._check_external_db_changes)

    # ========================================================================
    # INSTANT RUNTIME TR / EN LANGUAGE TOGGLE
    # ========================================================================

    def handle_toggle_language(self) -> None:
        """Toggle between Turkish ('tr') and English ('en') and update every widget in place."""
        toggle_lang()
        self._last_settings_mtime = self._get_settings_mtime()
        self.apply_language()
        self.refresh_all_views()
        self.set_status(t("status_lang_changed"), color=PALETTE["primary"])

    def apply_language(self) -> None:
        """Refresh all static labels, buttons, placeholders, and table headers to active language."""
        self.title(t("window_title"))
        self.badge_active_lbl.configure(text=t("shared_backend_active"))
        self.nav_header_lbl.configure(text=t("nav_header"))

        self.nav_buttons["dashboard"].configure(text=t("nav_dashboard"))
        self.nav_buttons["catalog"].configure(text=t("nav_catalog"))
        self.nav_buttons["members"].configure(text=t("nav_members"))
        self.nav_buttons["circulation"].configure(text=t("nav_circulation"))

        self.btn_lang.configure(text=t("btn_lang_toggle"))
        self.btn_sync.configure(text=t("btn_sync"))
        self.btn_reset.configure(text=t("btn_reset_db"))

        # Dashboard view labels
        self.dash_header_lbl.configure(text=t("dash_header"))
        self.btn_dash_quick_loan.configure(text=t("btn_quick_loan"))
        self.btn_dash_quick_member.configure(text=t("btn_quick_member"))
        self.dash_top_books_lbl.configure(text=t("dash_top_books"))
        self.dash_cat_dist_lbl.configure(text=t("dash_cat_dist"))

        # Catalog view labels
        self.cat_header_lbl.configure(text=t("cat_header"))
        self.btn_cat_add.configure(text=t("btn_add_book"))
        self.btn_cat_upd.configure(text=t("btn_update_copies"))
        self.btn_cat_del.configure(text=t("btn_delete_book"))
        self.lbl_cat_search.configure(text=t("lbl_param_search"))
        self.catalog_search_entry.configure(placeholder_text=t("ph_catalog_search"))
        self.btn_cat_search.configure(text=t("btn_search"))
        self.btn_cat_show_all.configure(text=t("btn_show_all"))

        # Members view labels
        self.mem_header_lbl.configure(text=t("mem_header"))
        self.btn_mem_reg.configure(text=t("btn_reg_member"))
        self.btn_mem_toggle.configure(text=t("btn_toggle_status"))
        self.btn_mem_del.configure(text=t("btn_delete_member"))
        self.lbl_mem_search.configure(text=t("lbl_mem_search"))
        self.member_search_entry.configure(placeholder_text=t("ph_mem_search"))
        self.btn_mem_search.configure(text=t("btn_search"))
        self.btn_mem_show_all.configure(text=t("btn_show_all"))

        # Circulation view labels
        self.circ_header_lbl.configure(text=t("circ_header"))
        self.sw_returned.configure(text=t("sw_show_returned"))
        self.btn_circ_issue.configure(text=t("btn_issue_loan"))
        self.btn_circ_return.configure(text=t("btn_return_loan"))
        self.fines_header_lbl.configure(text=t("fines_header"))
        self.btn_circ_reserve.configure(text=t("btn_reserve_book"))
        self.btn_circ_pay.configure(text=t("btn_pay_fine"))
        self.btn_circ_waive.configure(text=t("btn_waive_fine"))

    # ========================================================================
    # SIDEBAR & SHELL LAYOUT
    # ========================================================================

    def _build_sidebar(self) -> None:
        self.sidebar = ctk.CTkFrame(
            self,
            width=265,
            corner_radius=0,
            fg_color=PALETTE["bg_sidebar"],
            border_width=1,
            border_color=PALETTE["border"],
        )
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        self.sidebar.grid_propagate(False)

        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        logo_frame.pack(fill="x", padx=20, pady=(22, 14))

        ctk.CTkLabel(
            logo_frame,
            text="🏛️  LIBRARY OS",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color=PALETTE["text_main"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            logo_frame,
            text="COMP337 DBMS • 3NF SQLite",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#38BDF8",
        ).pack(anchor="w", pady=(2, 0))

        badge_frame = ctk.CTkFrame(
            self.sidebar,
            fg_color=PALETTE["bg_card_inner"],
            corner_radius=10,
            border_width=1,
            border_color=PALETTE["border"],
        )
        badge_frame.pack(fill="x", padx=16, pady=(0, 16))

        self.badge_active_lbl = ctk.CTkLabel(
            badge_frame,
            text=t("shared_backend_active"),
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=PALETTE["success"],
        )
        self.badge_active_lbl.pack(anchor="w", padx=12, pady=(8, 2))

        ctk.CTkLabel(
            badge_frame,
            text=f"DB: {self.db_info['db_name']} (8 Tables)\nPRAGMA foreign_keys = ON",
            font=ctk.CTkFont(size=11),
            text_color=PALETTE["text_muted"],
            justify="left",
        ).pack(anchor="w", padx=12, pady=(0, 8))

        self.nav_header_lbl = ctk.CTkLabel(
            self.sidebar,
            text=t("nav_header"),
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=PALETTE["text_muted"],
        )
        self.nav_header_lbl.pack(anchor="w", padx=22, pady=(4, 6))

        self.nav_buttons: Dict[str, ctk.CTkButton] = {}
        nav_items = [
            ("dashboard", t("nav_dashboard")),
            ("catalog", t("nav_catalog")),
            ("members", t("nav_members")),
            ("circulation", t("nav_circulation")),
        ]

        for key, label in nav_items:
            btn = ctk.CTkButton(
                self.sidebar,
                text=label,
                anchor="w",
                height=44,
                corner_radius=8,
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                fg_color="transparent",
                text_color=PALETTE["text_main"],
                hover_color="#334155",
                command=lambda k=key: self.show_view(k),
            )
            btn.pack(fill="x", padx=14, pady=4)
            self.nav_buttons[key] = btn

        # Bottom Actions (Language Switcher, Sync Refresh & Reset DB)
        bottom_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bottom_frame.pack(side="bottom", fill="x", padx=14, pady=16)

        self.btn_lang = ctk.CTkButton(
            bottom_frame,
            text=t("btn_lang_toggle"),
            height=40,
            fg_color=PALETTE["accent"],
            hover_color=PALETTE["primary_hover"],
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.handle_toggle_language,
        )
        self.btn_lang.pack(fill="x", pady=(0, 8))

        self.btn_sync = ctk.CTkButton(
            bottom_frame,
            text=t("btn_sync"),
            height=38,
            fg_color="#334155",
            hover_color="#475569",
            command=self._manual_sync,
        )
        self.btn_sync.pack(fill="x", pady=(0, 8))

        self.btn_reset = ctk.CTkButton(
            bottom_frame,
            text=t("btn_reset_db"),
            height=38,
            fg_color="#7F1D1D",
            hover_color=PALETTE["danger"],
            command=self._handle_reset_database,
        )
        self.btn_reset.pack(fill="x")

    def _build_main_container(self) -> None:
        self.content_area = ctk.CTkFrame(self, fg_color=PALETTE["bg_root"], corner_radius=0)
        self.content_area.grid(row=0, column=1, sticky="nsew", padx=20, pady=(18, 8))
        self.content_area.grid_columnconfigure(0, weight=1)
        self.content_area.grid_rowconfigure(0, weight=1)

        self.status_bar = ctk.CTkFrame(
            self,
            height=36,
            fg_color=PALETTE["bg_sidebar"],
            corner_radius=8,
            border_width=1,
            border_color=PALETTE["border"],
        )
        self.status_bar.grid(row=1, column=1, sticky="ew", padx=20, pady=(0, 14))

        self.status_label = ctk.CTkLabel(
            self.status_bar,
            text=t("status_ready", db=self.db_info["db_name"]),
            font=ctk.CTkFont(size=12),
            text_color=PALETTE["success"],
        )
        self.status_label.pack(side="left", padx=14, pady=6)

        self.views: Dict[str, ctk.CTkFrame] = {
            "dashboard": self._create_dashboard_view(),
            "catalog": self._create_catalog_view(),
            "members": self._create_members_view(),
            "circulation": self._create_circulation_view(),
        }

    def set_status(self, message: str, color: str = PALETTE["success"]) -> None:
        self.status_label.configure(text=message, text_color=color)

    def show_view(self, view_key: str) -> None:
        for key, btn in self.nav_buttons.items():
            if key == view_key:
                btn.configure(fg_color=PALETTE["primary"], text_color="#FFFFFF")
            else:
                btn.configure(fg_color="transparent", text_color=PALETTE["text_main"])

        for frame in self.views.values():
            frame.grid_forget()

        target = self.views[view_key]
        target.grid(row=0, column=0, sticky="nsew")
        self.refresh_all_views()

    def _manual_sync(self) -> None:
        self.apply_language()
        self.refresh_all_views()
        self.set_status(t("status_manual_sync"), PALETTE["success"])

    def _handle_reset_database(self) -> None:
        if messagebox.askyesno("Reset Database", t("cli_confirm_reset")):
            try:
                info = library_service.init_or_reset_system(force_reset=True)
                self._mark_local_db_change()
                self.set_status(f"⚡ {info['message']}", PALETTE["warning"])
                messagebox.showinfo("Reset", info["message"])
            except LibraryError as exc:
                self.set_status(f"✖ {exc}", PALETTE["danger"])
                messagebox.showerror("Error", str(exc))

    # ========================================================================
    # VIEW 1: ANALYTICS & KPI DASHBOARD
    # ========================================================================

    def _create_dashboard_view(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self.content_area, fg_color="transparent")
        frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
        frame.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(frame, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 14))

        self.dash_header_lbl = ctk.CTkLabel(
            header,
            text=t("dash_header"),
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=PALETTE["text_main"],
        )
        self.dash_header_lbl.pack(side="left")

        self.btn_dash_quick_loan = ctk.CTkButton(
            header,
            text=t("btn_quick_loan"),
            fg_color=PALETTE["success"],
            hover_color=PALETTE["success_hover"],
            width=160,
            command=self._open_issue_loan_dialog,
        )
        self.btn_dash_quick_loan.pack(side="right", padx=(8, 0))

        self.btn_dash_quick_member = ctk.CTkButton(
            header,
            text=t("btn_quick_member"),
            fg_color=PALETTE["primary"],
            hover_color=PALETTE["primary_hover"],
            width=160,
            command=self._open_register_member_dialog,
        )
        self.btn_dash_quick_member.pack(side="right")

        self.kpi_catalog = KPICard(frame, t("kpi_inventory_title"), "0", "0 / 0", PALETTE["primary"])
        self.kpi_catalog.grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=(0, 16))

        self.kpi_members = KPICard(frame, t("kpi_members_title"), "0", "0 • 0", PALETTE["accent"])
        self.kpi_members.grid(row=1, column=1, sticky="ew", padx=8, pady=(0, 16))

        self.kpi_loans = KPICard(frame, t("kpi_loans_title"), "0", "0 • 0", PALETTE["warning"])
        self.kpi_loans.grid(row=1, column=2, sticky="ew", padx=8, pady=(0, 16))

        self.kpi_fines = KPICard(frame, t("kpi_fines_title"), "$0.00", "$0.00", PALETTE["danger"])
        self.kpi_fines.grid(row=1, column=3, sticky="ew", padx=(8, 0), pady=(0, 16))

        bottom_split = ctk.CTkFrame(frame, fg_color="transparent")
        bottom_split.grid(row=2, column=0, columnspan=4, sticky="nsew")
        bottom_split.grid_columnconfigure(0, weight=3)
        bottom_split.grid_columnconfigure(1, weight=2)
        bottom_split.grid_rowconfigure(1, weight=1)

        self.dash_top_books_lbl = ctk.CTkLabel(
            bottom_split,
            text=t("dash_top_books"),
            font=ctk.CTkFont(size=15, weight="bold"),
        )
        self.dash_top_books_lbl.grid(row=0, column=0, sticky="w", padx=(0, 10), pady=(0, 6))

        self.dash_cat_dist_lbl = ctk.CTkLabel(
            bottom_split,
            text=t("dash_cat_dist"),
            font=ctk.CTkFont(size=15, weight="bold"),
        )
        self.dash_cat_dist_lbl.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=(0, 6))

        self.top_books_table = StyledDataTable(
            bottom_split,
            columns=[
                ("book_id", "col_id", 45, "center"),
                ("title", "col_book_title", 220, "w"),
                ("author_name", "col_author", 140, "w"),
                ("times_borrowed", "col_loans", 70, "center"),
                ("avail_ratio", "col_avail_total", 95, "center"),
            ],
        )
        self.top_books_table.grid(row=1, column=0, sticky="nsew", padx=(0, 10))

        self.cat_dist_table = StyledDataTable(
            bottom_split,
            columns=[
                ("category_name", "col_category", 180, "w"),
                ("distinct_titles", "col_titles", 65, "center"),
                ("available_copies", "col_avail", 65, "center"),
                ("total_loans", "col_loans", 65, "center"),
            ],
        )
        self.cat_dist_table.grid(row=1, column=1, sticky="nsew", padx=(10, 0))

        return frame

    # ========================================================================
    # VIEW 2: BOOK CATALOG MANAGEMENT
    # ========================================================================

    def _create_catalog_view(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self.content_area, fg_color="transparent")
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(2, weight=1)

        top_bar = ctk.CTkFrame(frame, fg_color="transparent")
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        self.cat_header_lbl = ctk.CTkLabel(
            top_bar,
            text=t("cat_header"),
            font=ctk.CTkFont(size=20, weight="bold"),
        )
        self.cat_header_lbl.pack(side="left")

        self.btn_cat_del = ctk.CTkButton(
            top_bar,
            text=t("btn_delete_book"),
            fg_color=PALETTE["danger"],
            hover_color=PALETTE["danger_hover"],
            width=165,
            command=self._handle_delete_selected_book,
        )
        self.btn_cat_del.pack(side="right", padx=(8, 0))

        self.btn_cat_upd = ctk.CTkButton(
            top_bar,
            text=t("btn_update_copies"),
            fg_color=PALETTE["warning"],
            hover_color=PALETTE["warning_hover"],
            width=175,
            command=self._handle_update_selected_book_copies,
        )
        self.btn_cat_upd.pack(side="right", padx=(8, 0))

        self.btn_cat_add = ctk.CTkButton(
            top_bar,
            text=t("btn_add_book"),
            fg_color=PALETTE["success"],
            hover_color=PALETTE["success_hover"],
            width=145,
            command=self._open_add_book_dialog,
        )
        self.btn_cat_add.pack(side="right")

        search_bar = ctk.CTkFrame(frame, fg_color=PALETTE["bg_card"], corner_radius=10)
        search_bar.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        self.lbl_cat_search = ctk.CTkLabel(
            search_bar,
            text=t("lbl_param_search"),
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.lbl_cat_search.pack(side="left", padx=(14, 8), pady=10)

        self.catalog_search_entry = ctk.CTkEntry(
            search_bar,
            placeholder_text=t("ph_catalog_search"),
            width=440,
        )
        self.catalog_search_entry.pack(side="left", padx=6, pady=10)
        self.catalog_search_entry.bind("<Return>", lambda _e: self._run_catalog_search())

        self.btn_cat_search = ctk.CTkButton(
            search_bar,
            text=t("btn_search"),
            width=100,
            fg_color=PALETTE["primary"],
            command=self._run_catalog_search,
        )
        self.btn_cat_search.pack(side="left", padx=6)

        self.btn_cat_show_all = ctk.CTkButton(
            search_bar,
            text=t("btn_show_all"),
            width=115,
            fg_color="#475569",
            command=self._reset_catalog_search,
        )
        self.btn_cat_show_all.pack(side="left", padx=4)

        self.books_table = StyledDataTable(
            frame,
            columns=[
                ("book_id", "col_id", 50, "center"),
                ("isbn", "col_isbn", 130, "w"),
                ("title", "col_title", 260, "w"),
                ("author_name", "col_author", 150, "w"),
                ("category_name", "col_category", 180, "w"),
                ("publisher", "col_publisher", 125, "w"),
                ("publication_year", "col_year", 65, "center"),
                ("shelf_location", "col_shelf", 80, "center"),
                ("copies_display", "col_avail_total", 105, "center"),
            ],
        )
        self.books_table.grid(row=2, column=0, sticky="nsew")

        return frame

    # ========================================================================
    # VIEW 3: MEMBER & STAFF DIRECTORY
    # ========================================================================

    def _create_members_view(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self.content_area, fg_color="transparent")
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(2, weight=1)

        top_bar = ctk.CTkFrame(frame, fg_color="transparent")
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        self.mem_header_lbl = ctk.CTkLabel(
            top_bar,
            text=t("mem_header"),
            font=ctk.CTkFont(size=20, weight="bold"),
        )
        self.mem_header_lbl.pack(side="left")

        self.btn_mem_del = ctk.CTkButton(
            top_bar,
            text=t("btn_delete_member"),
            fg_color=PALETTE["danger"],
            hover_color=PALETTE["danger_hover"],
            width=195,
            command=self._handle_delete_selected_member,
        )
        self.btn_mem_del.pack(side="right", padx=(8, 0))

        self.btn_mem_toggle = ctk.CTkButton(
            top_bar,
            text=t("btn_toggle_status"),
            fg_color=PALETTE["warning"],
            hover_color=PALETTE["warning_hover"],
            width=205,
            command=self._handle_toggle_member_status,
        )
        self.btn_mem_toggle.pack(side="right", padx=(8, 0))

        self.btn_mem_reg = ctk.CTkButton(
            top_bar,
            text=t("btn_reg_member"),
            fg_color=PALETTE["primary"],
            hover_color=PALETTE["primary_hover"],
            width=165,
            command=self._open_register_member_dialog,
        )
        self.btn_mem_reg.pack(side="right")

        search_bar = ctk.CTkFrame(frame, fg_color=PALETTE["bg_card"], corner_radius=10)
        search_bar.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        self.lbl_mem_search = ctk.CTkLabel(
            search_bar,
            text=t("lbl_mem_search"),
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.lbl_mem_search.pack(side="left", padx=(14, 8), pady=10)

        self.member_search_entry = ctk.CTkEntry(
            search_bar,
            placeholder_text=t("ph_mem_search"),
            width=450,
        )
        self.member_search_entry.pack(side="left", padx=6, pady=10)
        self.member_search_entry.bind("<Return>", lambda _e: self._run_member_search())

        self.btn_mem_search = ctk.CTkButton(
            search_bar,
            text=t("btn_search"),
            width=100,
            fg_color=PALETTE["primary"],
            command=self._run_member_search,
        )
        self.btn_mem_search.pack(side="left", padx=6)

        self.btn_mem_show_all = ctk.CTkButton(
            search_bar,
            text=t("btn_show_all"),
            width=115,
            fg_color="#475569",
            command=self._reset_member_search,
        )
        self.btn_mem_show_all.pack(side="left", padx=4)

        self.members_table = StyledDataTable(
            frame,
            columns=[
                ("member_id", "col_id", 50, "center"),
                ("full_name", "col_member_name", 170, "w"),
                ("email", "col_email", 220, "w"),
                ("phone", "col_phone", 115, "center"),
                ("tier_display", "col_tier", 105, "center"),
                ("membership_date", "col_joined", 105, "center"),
                ("status_display", "col_status", 95, "center"),
                ("loans_display", "col_active_total_loans", 130, "center"),
                ("fines_display", "col_unpaid_fines", 105, "e"),
            ],
        )
        self.members_table.grid(row=2, column=0, sticky="nsew")

        return frame

    # ========================================================================
    # VIEW 4: CIRCULATION DESK
    # ========================================================================

    def _create_circulation_view(self) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self.content_area, fg_color="transparent")
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(1, weight=3)
        frame.grid_rowconfigure(3, weight=2)

        top_bar = ctk.CTkFrame(frame, fg_color="transparent")
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        self.circ_header_lbl = ctk.CTkLabel(
            top_bar,
            text=t("circ_header"),
            font=ctk.CTkFont(size=20, weight="bold"),
        )
        self.circ_header_lbl.pack(side="left")

        self.show_all_loans_var = ctk.BooleanVar(value=False)
        self.sw_returned = ctk.CTkSwitch(
            top_bar,
            text=t("sw_show_returned"),
            variable=self.show_all_loans_var,
            command=self.refresh_all_views,
        )
        self.sw_returned.pack(side="right", padx=(14, 0))

        self.btn_circ_return = ctk.CTkButton(
            top_bar,
            text=t("btn_return_loan"),
            fg_color=PALETTE["warning"],
            hover_color=PALETTE["warning_hover"],
            width=175,
            command=self._handle_return_selected_loan,
        )
        self.btn_circ_return.pack(side="right", padx=(8, 0))

        self.btn_circ_issue = ctk.CTkButton(
            top_bar,
            text=t("btn_issue_loan"),
            fg_color=PALETTE["success"],
            hover_color=PALETTE["success_hover"],
            width=195,
            command=self._open_issue_loan_dialog,
        )
        self.btn_circ_issue.pack(side="right")

        self.loans_table = StyledDataTable(
            frame,
            height=9,
            columns=[
                ("loan_id", "col_loan_id", 65, "center"),
                ("book_title", "col_book_title", 250, "w"),
                ("member_name", "col_borrower", 155, "w"),
                ("staff_name", "col_staff", 145, "w"),
                ("loan_date", "col_loan_date", 95, "center"),
                ("due_date", "col_due_date", 95, "center"),
                ("return_date", "col_return_date", 95, "center"),
                ("status_display", "col_status", 95, "center"),
                ("fine_display", "col_fine", 85, "e"),
            ],
        )
        self.loans_table.grid(row=1, column=0, sticky="nsew", pady=(0, 14))

        bottom_header = ctk.CTkFrame(frame, fg_color="transparent")
        bottom_header.grid(row=2, column=0, sticky="ew", pady=(0, 6))

        self.fines_header_lbl = ctk.CTkLabel(
            bottom_header,
            text=t("fines_header"),
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        self.fines_header_lbl.pack(side="left")

        self.btn_circ_waive = ctk.CTkButton(
            bottom_header,
            text=t("btn_waive_fine"),
            fg_color="#475569",
            hover_color="#334155",
            width=160,
            command=lambda: self._handle_settle_selected_fine("Waived"),
        )
        self.btn_circ_waive.pack(side="right", padx=(8, 0))

        self.btn_circ_pay = ctk.CTkButton(
            bottom_header,
            text=t("btn_pay_fine"),
            fg_color=PALETTE["primary"],
            hover_color=PALETTE["primary_hover"],
            width=160,
            command=lambda: self._handle_settle_selected_fine("Paid"),
        )
        self.btn_circ_pay.pack(side="right", padx=(8, 0))

        self.btn_circ_reserve = ctk.CTkButton(
            bottom_header,
            text=t("btn_reserve_book"),
            fg_color=PALETTE["accent"],
            width=155,
            command=self._handle_place_reservation_prompt,
        )
        self.btn_circ_reserve.pack(side="right")

        self.fines_table = StyledDataTable(
            frame,
            height=6,
            columns=[
                ("fine_id", "col_fine_id", 65, "center"),
                ("loan_id", "col_loan_id", 65, "center"),
                ("member_name", "col_member_name", 170, "w"),
                ("book_title", "col_book_title", 260, "w"),
                ("amount_display", "col_amount", 95, "e"),
                ("issued_date", "col_issued_date", 105, "center"),
                ("paid_date", "col_settled_date", 105, "center"),
                ("status_display", "col_status", 95, "center"),
            ],
        )
        self.fines_table.grid(row=3, column=0, sticky="nsew")

        return frame

    # ========================================================================
    # DATA REFRESH & ACTION HANDLERS (USING SHARED LIBRARY_SERVICE.PY)
    # ========================================================================

    def refresh_all_views(self) -> None:
        try:
            report = library_service.get_analytics_report()
            kpis = report.get("kpis", {})

            self.kpi_catalog.update_content(
                t("kpi_inventory_val", titles=kpis.get("total_titles", 0)),
                t(
                    "kpi_inventory_sub",
                    avail=kpis.get("available_physical_copies", 0),
                    total=kpis.get("total_physical_copies", 0),
                ),
                title=t("kpi_inventory_title"),
            )
            total_members = kpis.get("active_members", 0) + kpis.get("suspended_members", 0)
            self.kpi_members.update_content(
                t("kpi_members_val", total=total_members),
                t(
                    "kpi_members_sub",
                    active=kpis.get("active_members", 0),
                    suspended=kpis.get("suspended_members", 0),
                ),
                title=t("kpi_members_title"),
            )
            total_active_loans = kpis.get("borrowed_loans", 0) + kpis.get("overdue_loans", 0)
            self.kpi_loans.update_content(
                t("kpi_loans_val", total=total_active_loans),
                t(
                    "kpi_loans_sub",
                    borrowed=kpis.get("borrowed_loans", 0),
                    overdue=kpis.get("overdue_loans", 0),
                ),
                title=t("kpi_loans_title"),
            )
            self.kpi_fines.update_content(
                f"${float(kpis.get('unpaid_fines_total', 0.0)):.2f}",
                t("kpi_fines_sub", collected=float(kpis.get("collected_fines_total", 0.0))),
                title=t("kpi_fines_title"),
            )

            top_books = report.get("top_books", [])
            for b in top_books:
                b["avail_ratio"] = f"{b['available_copies']} / {b['total_copies']}"
            self.top_books_table.populate(top_books)
            self.cat_dist_table.populate(report.get("categories", []))

            self._populate_books(library_service.list_all_books())
            self._populate_members(library_service.list_all_members())

            active_only = not self.show_all_loans_var.get()
            loans = library_service.list_loans(active_only=active_only)
            for l in loans:
                amt = float(l.get("fine_amount", 0.0))
                l["fine_display"] = f"${amt:.2f}" if amt > 0 else "-"
                l["status_display"] = tr_val(l["status"])

            self.loans_table.populate(
                loans,
                tag_resolver=lambda r, idx: (
                    "danger" if r["status"] == "Overdue" else ("warning" if r["status"] == "Borrowed" else ("even" if idx % 2 == 0 else "odd"))
                ),
            )

            fines = library_service.list_fines(unpaid_only=False)
            for f in fines:
                f["amount_display"] = f"${float(f['amount']):.2f}"
                f["status_display"] = tr_val(f["status"])
            self.fines_table.populate(
                fines,
                tag_resolver=lambda r, idx: "danger" if r["status"] == "Unpaid" else ("even" if idx % 2 == 0 else "odd"),
            )
        except LibraryError as exc:
            self.set_status(f"✖ {exc}", PALETTE["danger"])

    def _populate_books(self, books: list[Dict[str, Any]]) -> None:
        for b in books:
            b["copies_display"] = f"{b['available_copies']} / {b['total_copies']}"
        self.books_table.populate(
            books,
            tag_resolver=lambda r, idx: "danger" if r["available_copies"] == 0 else ("even" if idx % 2 == 0 else "odd"),
        )

    def _populate_members(self, members: list[Dict[str, Any]]) -> None:
        for m in members:
            active_cnt = m.get("active_loans", 0)
            total_cnt = m.get("total_loans", active_cnt)
            m["loans_display"] = f"{active_cnt} / {total_cnt}"
            m["fines_display"] = f"${float(m.get('unpaid_fines', 0.0)):.2f}"
            m["tier_display"] = tr_val(m.get("membership_tier", "Student"))
            m["status_display"] = tr_val(m.get("status", "Active"))
        self.members_table.populate(
            members,
            tag_resolver=lambda r, idx: "danger" if r["status"] == "Suspended" else ("even" if idx % 2 == 0 else "odd"),
        )

    # --- Catalog Actions ---
    def _run_catalog_search(self) -> None:
        kw = self.catalog_search_entry.get().strip()
        if not kw:
            self._reset_catalog_search()
            return
        try:
            results = library_service.search_catalog(kw)
            self._populate_books(results)
            self.set_status(f"🔍 '{kw}': {len(results)} record(s).", PALETTE["primary"])
        except LibraryError as exc:
            self.set_status(f"✖ {exc}", PALETTE["danger"])

    def _reset_catalog_search(self) -> None:
        self.catalog_search_entry.delete(0, "end")
        self._populate_books(library_service.list_all_books())

    def _open_add_book_dialog(self) -> None:
        authors = library_service.list_all_authors()
        categories = library_service.list_all_categories()

        def on_save(data: Dict[str, Any]) -> None:
            try:
                created = library_service.create_book(**data)
                self._mark_local_db_change()
                msg = f"'{created['title']}' (ID #{created['book_id']})"
                self.set_status(f"✔ {msg}", PALETTE["success"])
                messagebox.showinfo("OK", msg)
            except (LibraryError, ValueError) as exc:
                self.set_status(f"✖ {exc}", PALETTE["danger"])
                messagebox.showerror("Error", str(exc))

        AddBookDialog(self, authors, categories, on_save)

    def _handle_update_selected_book_copies(self) -> None:
        selected = self.books_table.get_selected_record()
        if not selected:
            messagebox.showwarning("Warning", "Select a book row first / Önce tablodan bir kitap seçin.")
            return

        new_total = simpledialog.askinteger(
            t("btn_update_copies"),
            f"'{selected['title']}' ({selected['available_copies']} / {selected['total_copies']}):",
            initialvalue=selected["total_copies"],
            minvalue=1,
            parent=self,
        )
        if new_total is None:
            return

        try:
            updated = library_service.adjust_book_copies(selected["book_id"], new_total)
            self._mark_local_db_change()
            self.set_status(
                f"✔ '{updated['title']}': {updated['available_copies']} / {updated['total_copies']}.",
                PALETTE["success"],
            )
        except LibraryError as exc:
            self.set_status(f"✖ {exc}", PALETTE["danger"])
            messagebox.showerror("Error", str(exc))

    def _handle_delete_selected_book(self) -> None:
        selected = self.books_table.get_selected_record()
        if not selected:
            messagebox.showwarning("Warning", "Select a book row first / Önce tablodan bir kitap seçin.")
            return

        if not messagebox.askyesno("Delete Book", f"Delete #{selected['book_id']} ('{selected['title']}')?"):
            return

        try:
            library_service.remove_book(selected["book_id"])
            self._mark_local_db_change()
            self.set_status(f"✔ #{selected['book_id']} ('{selected['title']}') deleted.", PALETTE["success"])
        except LibraryError as exc:
            self.set_status(f"✖ {exc}", PALETTE["danger"])
            messagebox.showerror("FK ON DELETE RESTRICT", str(exc))

    # --- Member Actions ---
    def _run_member_search(self) -> None:
        kw = self.member_search_entry.get().strip()
        if not kw:
            self._reset_member_search()
            return
        try:
            results = library_service.search_members(kw)
            self._populate_members(results)
            self.set_status(f"🔍 '{kw}': {len(results)} record(s).", PALETTE["primary"])
        except LibraryError as exc:
            self.set_status(f"✖ {exc}", PALETTE["danger"])

    def _reset_member_search(self) -> None:
        self.member_search_entry.delete(0, "end")
        self._populate_members(library_service.list_all_members())

    def _open_register_member_dialog(self) -> None:
        def on_save(data: Dict[str, Any]) -> None:
            try:
                created = library_service.register_member(**data)
                self._mark_local_db_change()
                msg = f"'{created['full_name']}' (ID #{created['member_id']})"
                self.set_status(f"✔ {msg}", PALETTE["success"])
                messagebox.showinfo("OK", msg)
            except LibraryError as exc:
                self.set_status(f"✖ {exc}", PALETTE["danger"])
                messagebox.showerror("Error", str(exc))

        RegisterMemberDialog(self, on_save)

    def _handle_toggle_member_status(self) -> None:
        selected = self.members_table.get_selected_record()
        if not selected:
            messagebox.showwarning("Warning", "Select a member row first / Önce tablodan bir üye seçin.")
            return

        target_status = "Suspended" if selected["status"] == "Active" else "Active"
        try:
            updated = library_service.change_member_status(selected["member_id"], target_status)
            self._mark_local_db_change()
            self.set_status(
                f"✔ #{updated['member_id']} ('{updated['full_name']}') -> {tr_val(target_status)}.",
                PALETTE["success"],
            )
        except LibraryError as exc:
            self.set_status(f"✖ {exc}", PALETTE["danger"])
            messagebox.showerror("Error", str(exc))

    def _handle_delete_selected_member(self) -> None:
        selected = self.members_table.get_selected_record()
        if not selected:
            messagebox.showwarning("Warning", "Select a member row first / Önce tablodan bir üye seçin.")
            return

        if not messagebox.askyesno("Delete Member", f"Delete #{selected['member_id']} ('{selected['full_name']}')?"):
            return

        try:
            removed = library_service.remove_member(selected["member_id"])
            self._mark_local_db_change()
            msg = f"#{removed['member_id']} ('{removed['full_name']}') deleted."
            self.set_status(f"✔ {msg}", PALETTE["success"])
            messagebox.showinfo("OK", msg)
        except LibraryError as exc:
            self.set_status(f"✖ {exc}", PALETTE["danger"])
            messagebox.showerror("FK ON DELETE RESTRICT", str(exc))

    # --- Circulation Actions ---
    def _open_issue_loan_dialog(self) -> None:
        books = library_service.list_all_books()
        members = library_service.list_all_members()
        staff_list = library_service.list_all_staff()

        def on_checkout(book_id: int, member_id: int, staff_id: int) -> None:
            try:
                receipt = library_service.borrow_book(book_id, member_id, staff_id)
                self._mark_local_db_change()
                msg = (
                    f"Loan #{receipt['loan_id']}\n"
                    f"• {receipt['book_title']}\n"
                    f"• {receipt['member_name']} ({tr_val(receipt['membership_tier'])})\n"
                    f"• Due: {receipt['due_date']} ({receipt['loan_days']}d)"
                )
                self.set_status(
                    f"✔ Loan #{receipt['loan_id']}: '{receipt['book_title']}' -> {receipt['member_name']}.",
                    PALETTE["success"],
                )
                messagebox.showinfo("OK", msg)
            except LibraryError as exc:
                self.set_status(f"✖ {exc}", PALETTE["danger"])
                messagebox.showerror("Business Rule Blocked", str(exc))

        IssueLoanDialog(self, books, members, staff_list, on_checkout)

    def _handle_return_selected_loan(self) -> None:
        selected = self.loans_table.get_selected_record()
        if not selected:
            messagebox.showwarning("Warning", "Select a loan row first / Önce bir ödünç kaydı seçin.")
            return

        try:
            res = library_service.return_borrowed_book(selected["loan_id"])
            self._mark_local_db_change()
            fine_note = (
                f"\n\n⚠ Late {res['overdue_days']}d -> Fine #{res['fine_id']}: ${res['fine_amount']:.2f}"
                if res["fine_amount"] > 0
                else "\n\n$0.00 Fine"
            )
            self.set_status(f"✔ Loan #{res['loan_id']} ('{res['book_title']}') Returned.", PALETTE["success"])
            messagebox.showinfo("Returned", f"Loan #{res['loan_id']} ('{res['book_title']}'){fine_note}")
        except LibraryError as exc:
            self.set_status(f"✖ {exc}", PALETTE["danger"])
            messagebox.showerror("Error", str(exc))

    def _handle_settle_selected_fine(self, action: str) -> None:
        selected = self.fines_table.get_selected_record()
        if not selected:
            messagebox.showwarning("Warning", "Select a fine row first / Önce bir ceza kaydı seçin.")
            return

        try:
            settled = library_service.pay_or_waive_fine(selected["fine_id"], action=action)
            self._mark_local_db_change()
            msg = f"Fine #{settled['fine_id']} (${settled['amount']:.2f}) -> {tr_val(settled['status'])}."
            self.set_status(f"✔ {msg}", PALETTE["success"])
            messagebox.showinfo("OK", msg)
        except LibraryError as exc:
            self.set_status(f"✖ {exc}", PALETTE["danger"])
            messagebox.showerror("Error", str(exc))

    def _handle_place_reservation_prompt(self) -> None:
        book_id = simpledialog.askinteger(t("btn_reserve_book"), "Book ID / Kitap ID:", minvalue=1, parent=self)
        if book_id is None:
            return
        member_id = simpledialog.askinteger(t("btn_reserve_book"), "Member ID / Üye ID:", minvalue=1, parent=self)
        if member_id is None:
            return

        try:
            res = library_service.reserve_book(book_id, member_id)
            self._mark_local_db_change()
            msg = f"Reservation #{res['reservation_id']}: '{res['book_title']}' -> {res['member_name']}"
            self.set_status(f"✔ {msg}", PALETTE["success"])
            messagebox.showinfo("OK", msg)
        except LibraryError as exc:
            self.set_status(f"✖ {exc}", PALETTE["danger"])
            messagebox.showerror("Error", str(exc))


def run_desktop_gui() -> None:
    """Launch the CustomTkinter Desktop GUI window."""
    app = LibraryDesktopApp()
    app.mainloop()
