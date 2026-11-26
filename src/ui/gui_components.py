"""
Reusable UI/UX Components, Color Tokens, Styled Data Tables, and Modal Dialogs
for the CustomTkinter Desktop GUI (Part 2 Frontend) with dynamic TR/EN localization.
"""

from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple

import customtkinter as ctk

from src.config import VALID_MEMBER_TIERS
from src.i18n import t, tr_val

# ============================================================================
# 1. MODERN UI/UX COLOR PALETTE & TYPOGRAPHY TOKENS
# ============================================================================

PALETTE = {
    "bg_root": "#0F172A",        # Deep Slate 900
    "bg_sidebar": "#1E293B",     # Slate 800
    "bg_card": "#1E293B",        # Slate 800
    "bg_card_inner": "#0F172A",  # Slate 900
    "border": "#334155",         # Slate 700
    "primary": "#3B82F6",        # Royal Blue 500
    "primary_hover": "#2563EB",  # Royal Blue 600
    "accent": "#6366F1",         # Indigo 500
    "success": "#10B981",        # Emerald 500
    "success_hover": "#059669",  # Emerald 600
    "warning": "#F59E0B",        # Amber 500
    "warning_hover": "#D97706",  # Amber 600
    "danger": "#EF4444",         # Rose/Red 500
    "danger_hover": "#DC2626",   # Rose/Red 600
    "text_main": "#F8FAFC",      # Slate 50
    "text_muted": "#94A3B8",     # Slate 400
    "table_bg": "#1E293B",
    "table_alt": "#172033",
    "table_header": "#0F172A",
    "table_selected": "#2563EB",
}


def apply_treeview_dark_style() -> None:
    """Configure ttk.Treeview to seamlessly match the CustomTkinter dark slate theme."""
    style = ttk.Style()
    style.theme_use("clam")

    style.configure(
        "Library.Treeview",
        background=PALETTE["table_bg"],
        foreground=PALETTE["text_main"],
        fieldbackground=PALETTE["table_bg"],
        borderwidth=0,
        rowheight=34,
        font=("Segoe UI", 10),
    )
    style.map(
        "Library.Treeview",
        background=[("selected", PALETTE["table_selected"])],
        foreground=[("selected", "#FFFFFF")],
    )

    style.configure(
        "Library.Treeview.Heading",
        background=PALETTE["table_header"],
        foreground="#38BDF8",
        borderwidth=0,
        relief="flat",
        padding=(10, 8),
        font=("Segoe UI Semibold", 10, "bold"),
    )
    style.map(
        "Library.Treeview.Heading",
        background=[("active", "#334155")],
        foreground=[("active", "#FFFFFF")],
    )


# ============================================================================
# 2. KPI METRIC CARD WIDGET
# ============================================================================

class KPICard(ctk.CTkFrame):
    """Modern dashboard metric card with accent top border, title, value, and subtitle."""

    def __init__(
        self,
        master: Any,
        title: str,
        value: str,
        subtitle: str,
        accent_color: str = PALETTE["primary"],
        **kwargs: Any,
    ) -> None:
        super().__init__(
            master,
            fg_color=PALETTE["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=PALETTE["border"],
            **kwargs,
        )

        self.accent_bar = ctk.CTkFrame(
            self,
            fg_color=accent_color,
            height=5,
            corner_radius=4,
        )
        self.accent_bar.pack(fill="x", padx=14, pady=(12, 6))

        self.title_lbl = ctk.CTkLabel(
            self,
            text=title.upper(),
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color=PALETTE["text_muted"],
            anchor="w",
        )
        self.title_lbl.pack(fill="x", padx=16, pady=(2, 0))

        self.value_lbl = ctk.CTkLabel(
            self,
            text=value,
            font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold"),
            text_color=PALETTE["text_main"],
            anchor="w",
        )
        self.value_lbl.pack(fill="x", padx=16, pady=(2, 2))

        self.sub_lbl = ctk.CTkLabel(
            self,
            text=subtitle,
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=accent_color,
            anchor="w",
        )
        self.sub_lbl.pack(fill="x", padx=16, pady=(0, 14))

    def update_content(self, value: str, subtitle: str, title: Optional[str] = None) -> None:
        """Dynamically refresh the KPI card title, value, and subtitle."""
        if title is not None:
            self.title_lbl.configure(text=title.upper())
        self.value_lbl.configure(text=value)
        self.sub_lbl.configure(text=subtitle)


# ============================================================================
# 3. STYLED DATA TABLE WIDGET (WRAPPING TTK.TREEVIEW)
# ============================================================================

class StyledDataTable(ctk.CTkFrame):
    """
    A dark-themed, scrollable data table with alternating row colors,
    dynamic column header localization, and row selection callback support.
    """

    def __init__(
        self,
        master: Any,
        columns: List[Tuple[str, str, int, str]],
        on_select: Optional[Callable[[Dict[str, Any]], None]] = None,
        height: int = 12,
        **kwargs: Any,
    ) -> None:
        """
        Args:
            columns: List of (col_key, i18n_header_key, width, anchor) tuples.
        """
        super().__init__(
            master,
            fg_color=PALETTE["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=PALETTE["border"],
            **kwargs,
        )
        self.columns_spec = columns
        self.on_select = on_select
        self._records_by_iid: Dict[str, Dict[str, Any]] = {}

        col_ids = [col[0] for col in columns]
        self.tree = ttk.Treeview(
            self,
            columns=col_ids,
            show="headings",
            style="Library.Treeview",
            selectmode="browse",
            height=height,
        )

        for col_key, header_i18n_key, width, anchor in columns:
            self.tree.heading(col_key, text=t(header_i18n_key), anchor=anchor)
            self.tree.column(col_key, width=width, minwidth=max(50, width // 2), anchor=anchor)

        self.tree.tag_configure("even", background=PALETTE["table_bg"])
        self.tree.tag_configure("odd", background=PALETTE["table_alt"])
        self.tree.tag_configure("danger", background="#3B1823", foreground="#FCA5A5")
        self.tree.tag_configure("warning", background="#332714", foreground="#FCD34D")
        self.tree.tag_configure("success", background=PALETTE["table_bg"], foreground="#6EE7B7")

        self.v_scroll = ctk.CTkScrollbar(self, orientation="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.v_scroll.set)

        self.tree.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        self.v_scroll.pack(side="right", fill="y", padx=(4, 10), pady=10)

        if self.on_select:
            self.tree.bind("<<TreeviewSelect>>", self._handle_select)

    def refresh_headers(self) -> None:
        """Update all column headings to the active language ('en' or 'tr')."""
        for col_key, header_i18n_key, _width, anchor in self.columns_spec:
            self.tree.heading(col_key, text=t(header_i18n_key), anchor=anchor)

    def _handle_select(self, _event: Any) -> None:
        selected = self.get_selected_record()
        if selected and self.on_select:
            self.on_select(selected)

    def populate(
        self,
        records: List[Dict[str, Any]],
        tag_resolver: Optional[Callable[[Dict[str, Any], int], str]] = None,
    ) -> None:
        """Clear and repopulate the table with a list of dictionary records."""
        self.refresh_headers()
        for iid in self.tree.get_children():
            self.tree.delete(iid)
        self._records_by_iid.clear()

        for idx, rec in enumerate(records):
            values = [rec.get(col[0], "") if rec.get(col[0]) is not None else "-" for col in self.columns_spec]
            default_tag = "even" if idx % 2 == 0 else "odd"
            row_tag = tag_resolver(rec, idx) if tag_resolver else default_tag
            iid = self.tree.insert("", "end", values=values, tags=(row_tag,))
            self._records_by_iid[iid] = rec

    def get_selected_record(self) -> Optional[Dict[str, Any]]:
        """Return the original dictionary for the currently selected table row."""
        sel = self.tree.selection()
        if not sel:
            return None
        return self._records_by_iid.get(sel[0])


# ============================================================================
# 4. MODAL DIALOG WINDOWS FOR DATA ENTRY (LOCALIZED EN/TR)
# ============================================================================

class AddBookDialog(ctk.CTkToplevel):
    """Modal window to add a new Book to the catalog."""

    def __init__(
        self,
        master: Any,
        authors: List[Dict[str, Any]],
        categories: List[Dict[str, Any]],
        on_submit: Callable[[Dict[str, Any]], None],
    ) -> None:
        super().__init__(master)
        self.title(t("dlg_add_book_title"))
        self.geometry("500x580")
        self.resizable(False, False)
        self.configure(fg_color=PALETTE["bg_root"])
        self.transient(master)
        self.grab_set()

        self.authors = authors
        self.categories = categories
        self.on_submit = on_submit

        container = ctk.CTkFrame(self, fg_color=PALETTE["bg_card"], corner_radius=12)
        container.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            container,
            text=t("dlg_add_book_title"),
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=PALETTE["text_main"],
        ).pack(anchor="w", padx=20, pady=(18, 12))

        self.isbn_entry = self._add_field(container, t("dlg_isbn"), "978-0134685991")
        self.title_entry = self._add_field(container, t("dlg_book_title"), "Effective Java")

        ctk.CTkLabel(container, text=t("dlg_author"), text_color=PALETTE["text_muted"]).pack(
            anchor="w", padx=20, pady=(6, 2)
        )
        author_options = [f"{a['author_id']} - {a['full_name']}" for a in authors]
        self.author_combo = ctk.CTkComboBox(container, values=author_options, width=420)
        self.author_combo.pack(padx=20, pady=(0, 6))

        ctk.CTkLabel(container, text=t("dlg_category"), text_color=PALETTE["text_muted"]).pack(
            anchor="w", padx=20, pady=(6, 2)
        )
        cat_options = [f"{c['category_id']} - {c['category_name']}" for c in categories]
        self.cat_combo = ctk.CTkComboBox(container, values=cat_options, width=420)
        self.cat_combo.pack(padx=20, pady=(0, 6))

        row1 = ctk.CTkFrame(container, fg_color="transparent")
        row1.pack(fill="x", padx=20, pady=4)
        self.publisher_entry = self._add_inline_field(row1, t("dlg_publisher"), "Addison-Wesley", side="left")
        self.year_entry = self._add_inline_field(row1, t("dlg_pub_year"), "2024", side="right")

        row2 = ctk.CTkFrame(container, fg_color="transparent")
        row2.pack(fill="x", padx=20, pady=4)
        self.shelf_entry = self._add_inline_field(row2, t("dlg_shelf"), "CS-SE-03", side="left")
        self.copies_entry = self._add_inline_field(row2, t("dlg_total_copies"), "3", side="right")

        btn_row = ctk.CTkFrame(container, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=(20, 16))

        ctk.CTkButton(
            btn_row,
            text=t("btn_cancel"),
            fg_color="#475569",
            hover_color="#334155",
            width=120,
            command=self.destroy,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            btn_row,
            text=t("btn_save_book"),
            fg_color=PALETTE["success"],
            hover_color=PALETTE["success_hover"],
            width=160,
            command=self._submit,
        ).pack(side="right")

    def _add_field(self, parent: Any, label: str, placeholder: str) -> ctk.CTkEntry:
        ctk.CTkLabel(parent, text=label, text_color=PALETTE["text_muted"]).pack(
            anchor="w", padx=20, pady=(6, 2)
        )
        entry = ctk.CTkEntry(parent, placeholder_text=placeholder, width=420)
        entry.pack(padx=20, pady=(0, 4))
        return entry

    def _add_inline_field(self, parent: Any, label: str, default_val: str, side: str) -> ctk.CTkEntry:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(side=side, fill="x", expand=True, padx=(0 if side == "left" else 6, 6 if side == "left" else 0))
        ctk.CTkLabel(frame, text=label, text_color=PALETTE["text_muted"]).pack(anchor="w")
        entry = ctk.CTkEntry(frame)
        entry.insert(0, default_val)
        entry.pack(fill="x", pady=(2, 0))
        return entry

    def _submit(self) -> None:
        author_id = int(self.author_combo.get().split(" - ")[0])
        cat_id = int(self.cat_combo.get().split(" - ")[0])
        payload = {
            "isbn": self.isbn_entry.get().strip(),
            "title": self.title_entry.get().strip(),
            "author_id": author_id,
            "category_id": cat_id,
            "publisher": self.publisher_entry.get().strip(),
            "publication_year": int(self.year_entry.get().strip() or "2024"),
            "shelf_location": self.shelf_entry.get().strip(),
            "total_copies": int(self.copies_entry.get().strip() or "1"),
        }
        self.on_submit(payload)
        self.destroy()


class RegisterMemberDialog(ctk.CTkToplevel):
    """Modal window to register a new Library Member."""

    def __init__(self, master: Any, on_submit: Callable[[Dict[str, Any]], None]) -> None:
        super().__init__(master)
        self.title(t("dlg_reg_member_title"))
        self.geometry("460x470")
        self.resizable(False, False)
        self.configure(fg_color=PALETTE["bg_root"])
        self.transient(master)
        self.grab_set()
        self.on_submit = on_submit

        container = ctk.CTkFrame(self, fg_color=PALETTE["bg_card"], corner_radius=12)
        container.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            container,
            text=t("dlg_reg_member_title"),
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=PALETTE["text_main"],
        ).pack(anchor="w", padx=20, pady=(18, 12))

        self.fname_entry = self._add_field(container, t("dlg_fname"), "Grace")
        self.lname_entry = self._add_field(container, t("dlg_lname"), "Hopper")
        self.email_entry = self._add_field(container, t("dlg_email"), "grace.hopper@university.edu")
        self.phone_entry = self._add_field(container, t("dlg_phone"), "+1-555-0199")

        ctk.CTkLabel(container, text=t("dlg_tier"), text_color=PALETTE["text_muted"]).pack(
            anchor="w", padx=20, pady=(8, 2)
        )
        self.tier_combo = ctk.CTkComboBox(container, values=list(VALID_MEMBER_TIERS), width=380)
        self.tier_combo.set("Student")
        self.tier_combo.pack(padx=20, pady=(0, 12))

        btn_row = ctk.CTkFrame(container, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=(14, 14))

        ctk.CTkButton(
            btn_row,
            text=t("btn_cancel"),
            fg_color="#475569",
            hover_color="#334155",
            width=110,
            command=self.destroy,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            btn_row,
            text=t("btn_save_member"),
            fg_color=PALETTE["primary"],
            hover_color=PALETTE["primary_hover"],
            width=160,
            command=self._submit,
        ).pack(side="right")

    def _add_field(self, parent: Any, label: str, placeholder: str) -> ctk.CTkEntry:
        ctk.CTkLabel(parent, text=label, text_color=PALETTE["text_muted"]).pack(
            anchor="w", padx=20, pady=(6, 2)
        )
        entry = ctk.CTkEntry(parent, placeholder_text=placeholder, width=380)
        entry.pack(padx=20, pady=(0, 4))
        return entry

    def _submit(self) -> None:
        payload = {
            "first_name": self.fname_entry.get().strip(),
            "last_name": self.lname_entry.get().strip(),
            "email": self.email_entry.get().strip(),
            "phone": self.phone_entry.get().strip() or None,
            "membership_tier": self.tier_combo.get().strip(),
        }
        self.on_submit(payload)
        self.destroy()


class IssueLoanDialog(ctk.CTkToplevel):
    """Modal window to issue a new Book Loan (Borrow Book transaction)."""

    def __init__(
        self,
        master: Any,
        books: List[Dict[str, Any]],
        members: List[Dict[str, Any]],
        staff_list: List[Dict[str, Any]],
        on_submit: Callable[[int, int, int], None],
    ) -> None:
        super().__init__(master)
        self.title(t("dlg_issue_loan_title"))
        self.geometry("540x430")
        self.resizable(False, False)
        self.configure(fg_color=PALETTE["bg_root"])
        self.transient(master)
        self.grab_set()
        self.on_submit = on_submit

        container = ctk.CTkFrame(self, fg_color=PALETTE["bg_card"], corner_radius=12)
        container.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            container,
            text=t("dlg_issue_loan_title"),
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=PALETTE["text_main"],
        ).pack(anchor="w", padx=20, pady=(18, 6))

        ctk.CTkLabel(
            container,
            text=t("dlg_issue_loan_sub"),
            font=ctk.CTkFont(size=12),
            text_color=PALETTE["text_muted"],
        ).pack(anchor="w", padx=20, pady=(0, 12))

        ctk.CTkLabel(container, text=t("dlg_select_book"), text_color=PALETTE["text_muted"]).pack(
            anchor="w", padx=20, pady=(6, 2)
        )
        book_vals = [
            f"{b['book_id']} - {b['title']} ({b['available_copies']}/{b['total_copies']})"
            for b in books
        ]
        self.book_combo = ctk.CTkComboBox(container, values=book_vals, width=460)
        self.book_combo.pack(padx=20, pady=(0, 8))

        ctk.CTkLabel(container, text=t("dlg_select_member"), text_color=PALETTE["text_muted"]).pack(
            anchor="w", padx=20, pady=(6, 2)
        )
        member_vals = [
            f"{m['member_id']} - {m['full_name']} [{tr_val(m['membership_tier'])} | {tr_val(m['status'])}]"
            for m in members
        ]
        self.member_combo = ctk.CTkComboBox(container, values=member_vals, width=460)
        self.member_combo.pack(padx=20, pady=(0, 8))

        ctk.CTkLabel(container, text=t("dlg_select_staff"), text_color=PALETTE["text_muted"]).pack(
            anchor="w", padx=20, pady=(6, 2)
        )
        staff_vals = [f"{s['staff_id']} - {s['full_name']} ({tr_val(s['role'])})" for s in staff_list]
        self.staff_combo = ctk.CTkComboBox(container, values=staff_vals, width=460)
        self.staff_combo.pack(padx=20, pady=(0, 16))

        btn_row = ctk.CTkFrame(container, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=(12, 14))

        ctk.CTkButton(
            btn_row,
            text=t("btn_cancel"),
            fg_color="#475569",
            hover_color="#334155",
            width=110,
            command=self.destroy,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            btn_row,
            text=t("btn_confirm_checkout"),
            fg_color=PALETTE["success"],
            hover_color=PALETTE["success_hover"],
            width=170,
            command=self._submit,
        ).pack(side="right")

    def _submit(self) -> None:
        book_id = int(self.book_combo.get().split(" - ")[0])
        member_id = int(self.member_combo.get().split(" - ")[0])
        staff_id = int(self.staff_combo.get().split(" - ")[0])
        self.on_submit(book_id, member_id, staff_id)
        self.destroy()
