# Ödünç verme ve iade işlemleri sekmesi

from typing import Callable

from PySide6.QtCore import QDate, QSize, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QCompleter,
    QDateEdit,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src import queries
from src.database import DatabaseError
from src.gui.animations import AnimatedDialog
from src.gui.i18n import gt, gval
from src.gui.icons import fa_icon, serif_font
from src.gui.theme import (
    add_menu_action,
    ask_confirm,
    attach_context_menu,
    btn_label,
    make_item,
    make_status_item,
    make_table,
    show_error,
    show_info,
    show_warning,
)


def _setup_searchable_combo(combo: QComboBox) -> None:
    # Çok kayıtlı açılır listelerde yazarak filtreleme (contains) desteği ekle
    combo.setEditable(True)
    combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
    completer = combo.completer()
    if completer is not None:
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)


def _resolve_combo_id(combo: QComboBox, field_label: str) -> int:
    data = combo.currentData()
    if data is not None:
        return int(data)
    txt = combo.currentText().strip()
    idx = combo.findText(txt, Qt.MatchFlag.MatchFixedString)
    if idx >= 0 and combo.itemData(idx) is not None:
        return int(combo.itemData(idx))
    raise ValueError(f"Please select a valid record for '{field_label}'.")


class CheckoutDialog(AnimatedDialog):
    # Atomik kitap ödünç verme modal penceresi (INSERT INTO loans + UPDATE books + UPDATE reservations)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.saved = False
        self.setModal(True)
        self.setFixedWidth(560)
        self.setWindowTitle(gt("co_dlg_title"))
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        heading = QLabel(gt("co_dlg_title"))
        heading.setFont(serif_font(19, QFont.Weight.Bold))
        root.addWidget(heading)

        card = QFrame()
        card.setObjectName("Card")
        form = QFormLayout(card)
        form.setContentsMargins(18, 16, 18, 16)
        form.setSpacing(11)

        self.book_cb = QComboBox()
        _setup_searchable_combo(self.book_cb)
        for b in queries.list_books():
            avail = int(b["available_copies"])
            tag = f"{b['stock']}" if avail > 0 else f"{b['stock']} - {gt('out_short').upper()}"
            self.book_cb.addItem(
                f"#{b['book_id']} - {b['title']} ({b['author_name']}) [{tag}]",
                int(b["book_id"]),
            )

        self.member_cb = QComboBox()
        _setup_searchable_combo(self.member_cb)
        for m in queries.list_members():
            self.member_cb.addItem(
                f"#{m['member_id']} - {m['full_name']} ({gval(m['membership_tier'])} • {gval(m['status'])})",
                int(m["member_id"]),
            )

        self.staff_cb = QComboBox()
        _setup_searchable_combo(self.staff_cb)
        for s in queries.search_staff():
            self.staff_cb.addItem(
                f"#{s['staff_id']} - {s['full_name']} ({gval(s['role'])})",
                int(s["staff_id"]),
            )

        due_row = QHBoxLayout()
        due_row.setSpacing(8)
        self.custom_due_chk = QCheckBox(gt("use_custom_date"))
        self.due_date_edit = QDateEdit()
        self.due_date_edit.setCalendarPopup(True)
        self.due_date_edit.setDisplayFormat("yyyy-MM-dd")
        self.due_date_edit.setDate(QDate.currentDate().addDays(15))
        self.due_date_edit.setEnabled(False)
        self.custom_due_chk.toggled.connect(self.due_date_edit.setEnabled)
        due_row.addWidget(self.custom_due_chk)
        due_row.addWidget(self.due_date_edit, 1)

        presets_row = QHBoxLayout()
        presets_row.setSpacing(6)
        for days, key in ((7, "co_preset_7"), (15, "co_preset_15"), (30, "co_preset_30")):
            p_btn = QPushButton(btn_label(gt(key)))
            p_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            p_btn.clicked.connect(lambda _c=False, d=days: self._apply_due_preset(d))
            presets_row.addWidget(p_btn)
        presets_row.addStretch()

        note_lbl = QLabel(gt("co_note"))
        note_lbl.setObjectName("MutedText")
        note_lbl.setWordWrap(True)

        form.addRow(self._lbl(gt("co_f_book") + " *"), self.book_cb)
        form.addRow(self._lbl(gt("co_f_member") + " *"), self.member_cb)
        form.addRow(self._lbl(gt("co_f_staff") + " *"), self.staff_cb)
        form.addRow(self._lbl(gt("co_f_due")), due_row)
        form.addRow("", presets_row)
        form.addRow("", note_lbl)
        root.addWidget(card)

        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton(gt("btn_cancel"))
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton(btn_label(gt("loans_btn_checkout")))
        save_btn.setObjectName("PrimaryBtn")
        save_btn.setIcon(fa_icon("hand-holding", "#FAF7F0", 13))
        save_btn.clicked.connect(self._on_submit)
        btns.addWidget(cancel_btn)
        btns.addWidget(save_btn)
        root.addLayout(btns)

    @staticmethod
    def _lbl(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("FieldLabel")
        return lbl

    def _apply_due_preset(self, days: int) -> None:
        self.custom_due_chk.setChecked(True)
        self.due_date_edit.setDate(QDate.currentDate().addDays(days))

    def _on_submit(self) -> None:
        try:
            book_id = _resolve_combo_id(self.book_cb, gt("co_f_book"))
            member_id = _resolve_combo_id(self.member_cb, gt("co_f_member"))
            staff_id = _resolve_combo_id(self.staff_cb, gt("co_f_staff"))
            due_str = (
                self.due_date_edit.date().toString("yyyy-MM-dd")
                if self.custom_due_chk.isChecked()
                else ""
            )

            res = queries.borrow_book(
                book_id=book_id,
                member_id=member_id,
                staff_id=staff_id,
                custom_due_date=due_str,
            )
            self.saved = True
            show_info(
                self,
                gt("co_done_t"),
                gt(
                    "co_done_m",
                    loan_id=res["loan_id"],
                    book=res["book_title"],
                    member=res["member_name"],
                    start=res["loan_date"],
                    due=res["due_date"],
                ),
            )
            self.accept()
        except ValueError as err:
            show_warning(self, gt("err_val_title"), str(err))
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))


class ReturnPickerDialog(AnimatedDialog):
    # Tablodan satır seçilmeden 'İade Al' tıklandığında aktif ödünçleri seçtiren pencere

    def __init__(self, active_loans: list[dict], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.selected_loan_id: int | None = None
        self.setModal(True)
        self.setFixedWidth(530)
        self.setWindowTitle(gt("ret_dlg_title"))

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        heading = QLabel(gt("ret_dlg_title"))
        heading.setFont(serif_font(19, QFont.Weight.Bold))
        root.addWidget(heading)

        card = QFrame()
        card.setObjectName("Card")
        form = QFormLayout(card)
        form.setContentsMargins(18, 16, 18, 16)
        form.setSpacing(10)

        self.loan_cb = QComboBox()
        _setup_searchable_combo(self.loan_cb)
        for l in active_loans:
            self.loan_cb.addItem(
                f"#{l['loan_id']} - {l['book_title']} • {l['member_name']} ({gval(l['status'])}, Due: {l['due_date']})",
                int(l["loan_id"]),
            )

        lbl = QLabel(gt("ret_f_loan") + " *")
        lbl.setObjectName("FieldLabel")
        form.addRow(lbl, self.loan_cb)
        root.addWidget(card)

        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton(gt("btn_cancel"))
        cancel_btn.clicked.connect(self.reject)

        ok_btn = QPushButton(btn_label(gt("loans_btn_return")))
        ok_btn.setObjectName("SuccessBtn")
        ok_btn.setIcon(fa_icon("rotate-left", "#FAF7F0", 13))
        ok_btn.clicked.connect(self._on_pick)
        btns.addWidget(cancel_btn)
        btns.addWidget(ok_btn)
        root.addLayout(btns)

    def _on_pick(self) -> None:
        try:
            self.selected_loan_id = _resolve_combo_id(self.loan_cb, gt("ret_f_loan"))
            self.accept()
        except ValueError as err:
            show_warning(self, gt("err_val_title"), str(err))


class LoansTab(QWidget):
    # 4 tablolu INNER JOIN ödünç listesi, parametreli filtreleme, ödünç verme ve iade alma ekranı

    def __init__(
        self,
        global_refresh_cb: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.global_refresh_cb = global_refresh_cb
        self._updating_filters = False
        self._rows_cache: dict[int, dict] = {}
        self._build_ui()
        self.retranslate_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)

        header_row = QHBoxLayout()
        t_col = QVBoxLayout()
        t_col.setSpacing(2)
        self.heading_lbl = QLabel()
        self.heading_lbl.setFont(serif_font(19, QFont.Weight.Bold))
        self.sub_lbl = QLabel()
        self.sub_lbl.setObjectName("MutedText")
        self.sub_lbl.setWordWrap(True)
        t_col.addWidget(self.heading_lbl)
        t_col.addWidget(self.sub_lbl)

        header_row.addLayout(t_col, 1)
        header_row.addStretch()

        self.btn_checkout = QPushButton()
        self.btn_checkout.setObjectName("PrimaryBtn")
        self.btn_checkout.setIcon(fa_icon("hand-holding", "#FAF7F0", 13))
        self.btn_checkout.setIconSize(QSize(14, 14))
        self.btn_checkout.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_checkout.clicked.connect(self._on_checkout)

        self.btn_return = QPushButton()
        self.btn_return.setObjectName("SuccessBtn")
        self.btn_return.setIcon(fa_icon("rotate-left", "#FAF7F0", 13))
        self.btn_return.setIconSize(QSize(14, 14))
        self.btn_return.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_return.clicked.connect(self._on_return)

        header_row.addWidget(self.btn_checkout)
        header_row.addWidget(self.btn_return)
        root.addLayout(header_row)

        # Parametreli Arama ve Durum Filtresi
        filter_card = QFrame()
        filter_card.setObjectName("Card")
        f_row = QHBoxLayout(filter_card)
        f_row.setContentsMargins(14, 10, 14, 10)
        f_row.setSpacing(10)

        self.search_in = QLineEdit()
        self.search_in.setClearButtonEnabled(True)
        self.search_in.addAction(
            fa_icon("magnifying-glass", "#6E655B", 13),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        self.search_in.textChanged.connect(self._on_filter_changed)

        self.status_cb = QComboBox()
        self.status_cb.setMinimumWidth(175)
        self.status_cb.currentIndexChanged.connect(self._on_filter_changed)

        self.btn_clear = QPushButton()
        self.btn_clear.setIcon(fa_icon("filter-circle-xmark", "#544B42", 13))
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.clicked.connect(self._on_clear_filters)

        self.count_lbl = QLabel("0")
        self.count_lbl.setObjectName("CountBadge")

        f_row.addWidget(self.search_in, 1)
        f_row.addWidget(self.status_cb)
        f_row.addWidget(self.btn_clear)
        f_row.addWidget(self.count_lbl)
        root.addWidget(filter_card)

        # Ödünç Tablosu
        table_card = QFrame()
        table_card.setObjectName("Card")
        t_lay = QVBoxLayout(table_card)
        t_lay.setContentsMargins(12, 12, 12, 12)
        self.table = make_table(8, stretch_cols=(1, 2, 3))
        self.table.itemDoubleClicked.connect(lambda _item: self._on_return_selected_only())
        attach_context_menu(self.table, self._build_context_menu)
        t_lay.addWidget(self.table, 1)
        root.addWidget(table_card, 1)

    def _build_context_menu(self, menu: QMenu) -> None:
        sel = self._selected_loan_row()
        if sel and sel["status"] != "Returned":
            add_menu_action(
                menu,
                gt("loans_btn_return"),
                fa_icon("rotate-left", "#2D5A3C", 13),
                self._on_return,
            )
        add_menu_action(
            menu,
            gt("loans_btn_checkout"),
            fa_icon("hand-holding", "#214234", 13),
            self._on_checkout,
        )

    def retranslate_ui(self) -> None:
        self._updating_filters = True
        prev_st = self.status_cb.currentData() or "All"

        self.heading_lbl.setText(gt("loans_heading"))
        self.sub_lbl.setText(gt("loans_sub"))
        self.btn_checkout.setText(btn_label(gt("loans_btn_checkout")))
        self.btn_return.setText(btn_label(gt("loans_btn_return")))
        self.search_in.setPlaceholderText(gt("loans_search_ph"))
        self.btn_clear.setText(btn_label(gt("btn_clear_filters")))

        self.status_cb.clear()
        self.status_cb.addItem(gt("loans_status_all"), "All")
        for raw_s in ("Borrowed", "Overdue", "Returned"):
            self.status_cb.addItem(gval(raw_s), raw_s)
        idx = self.status_cb.findData(prev_st)
        if idx >= 0:
            self.status_cb.setCurrentIndex(idx)

        self.table.setHorizontalHeaderLabels(
            [
                gt("col_loan_id"),
                gt("col_title"),
                gt("col_member"),
                gt("col_staff"),
                gt("col_loan_date"),
                gt("col_due_date"),
                gt("col_return_date"),
                gt("col_status"),
            ]
        )
        self._updating_filters = False
        self.refresh_data()

    def _on_filter_changed(self) -> None:
        if not self._updating_filters:
            self.refresh_data()

    def _on_clear_filters(self) -> None:
        self._updating_filters = True
        self.search_in.clear()
        self.status_cb.setCurrentIndex(0)
        self._updating_filters = False
        self.refresh_data()

    def refresh_data(self) -> None:
        try:
            kw = self.search_in.text().strip()
            st = self.status_cb.currentData() or "All"
            rows = queries.search_loans(keyword=kw, status=st)
            self._rows_cache = {int(r["loan_id"]): r for r in rows}
            self.count_lbl.setText(gt("records_count", cnt=len(rows)))

            self.table.setSortingEnabled(False)
            self.table.setRowCount(len(rows))
            for idx, r in enumerate(rows):
                lid = int(r["loan_id"])
                self.table.setItem(
                    idx,
                    0,
                    make_item(f"#{lid}", Qt.AlignmentFlag.AlignCenter, bold=True, user_data=lid),
                )
                self.table.setItem(idx, 1, make_item(r["book_title"], bold=True, serif=True))
                self.table.setItem(idx, 2, make_item(r["member_name"]))
                self.table.setItem(idx, 3, make_item(r["staff_name"]))
                self.table.setItem(idx, 4, make_item(r["loan_date"], Qt.AlignmentFlag.AlignCenter))
                due_color = "#962B1F" if r["status"] == "Overdue" else None
                self.table.setItem(
                    idx,
                    5,
                    make_item(
                        r["due_date"],
                        Qt.AlignmentFlag.AlignCenter,
                        bold=(r["status"] == "Overdue"),
                        color_hex=due_color,
                    ),
                )
                self.table.setItem(
                    idx,
                    6,
                    make_item(r["return_date"], Qt.AlignmentFlag.AlignCenter),
                )
                self.table.setItem(idx, 7, make_status_item(r["status"]))

            self.table.setSortingEnabled(True)
            self.table.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        except (ValueError, DatabaseError) as err:
            show_error(self, gt("err_db_title"), str(err))

    def _on_checkout(self) -> None:
        dlg = CheckoutDialog(self)
        if dlg.exec() and dlg.saved:
            self.global_refresh_cb()

    def _selected_loan_row(self) -> dict | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if item is None:
            return None
        lid = int(item.data(Qt.ItemDataRole.UserRole))
        return self._rows_cache.get(lid)

    def _on_return_selected_only(self) -> None:
        sel = self._selected_loan_row()
        if sel and sel["status"] != "Returned":
            self._execute_return(sel)

    def _on_return(self) -> None:
        sel = self._selected_loan_row()
        if sel is not None and sel["status"] != "Returned":
            if ask_confirm(
                self,
                gt("ret_confirm_t"),
                gt(
                    "ret_confirm_m",
                    id=sel["loan_id"],
                    book=sel["book_title"],
                    member=sel["member_name"],
                    due=sel["due_date"],
                ),
            ):
                self._execute_return(sel)
            return

        # Seçili aktif satır yoksa aktif/gecikmiş ödünç seçici aç
        active_loans = [
            r for r in queries.list_loans() if r["status"] in ("Borrowed", "Overdue")
        ]
        if not active_loans:
            show_info(self, gt("ret_dlg_title"), gt("ret_none_active"))
            return

        picker = ReturnPickerDialog(active_loans, self)
        if picker.exec() and picker.selected_loan_id is not None:
            matched = next(
                (x for x in active_loans if int(x["loan_id"]) == picker.selected_loan_id),
                None,
            )
            if matched:
                self._execute_return(matched)

    def _execute_return(self, loan_row: dict) -> None:
        try:
            res = queries.return_book(int(loan_row["loan_id"]))
            self.global_refresh_cb()
            if res["fine_amount"] > 0:
                msg = gt(
                    "ret_done_late",
                    id=res["loan_id"],
                    book=res["book_title"],
                    ret=res["return_date"],
                    days=res["overdue_days"],
                    fee=res["fine_amount"],
                )
            else:
                msg = gt(
                    "ret_done_ontime",
                    id=res["loan_id"],
                    book=res["book_title"],
                    ret=res["return_date"],
                )
            show_info(self, gt("ret_done_t"), msg)
        except (ValueError, DatabaseError) as err:
            show_error(self, gt("err_db_title"), str(err))
