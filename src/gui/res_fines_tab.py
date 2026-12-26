# Rezervasyon kuyruğu, gecikme cezaları ve tarih senkronizasyonu sekmesi

from typing import Callable

from PySide6.QtCore import QDate, QSize, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDateEdit,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from src import queries
from src.database import DatabaseError
from src.gui.animations import AnimatedDialog, fade_in_widget
from src.gui.i18n import gt, gval
from src.gui.icons import fa_icon, serif_font
from src.gui.loans_tab import _reset_combo_cursor, _resolve_combo_id, _setup_searchable_combo
from src.gui.theme import (
    ModernCheckBox,
    TableSelectionBar,
    add_menu_action,
    ask_confirm,
    attach_context_menu,
    btn_label,
    enable_checkbox_column,
    make_item,
    make_status_item,
    make_table,
    segment_button_style,
    show_error,
    show_info,
    show_warning,
)


class AddReservationDialog(AnimatedDialog):
    # Yeni kitap rezervasyonu oluşturma penceresi (INSERT INTO reservations)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.saved = False
        self.setModal(True)
        self.setFixedWidth(530)
        self.setWindowTitle(gt("res_add_dlg"))

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        heading = QLabel(gt("res_add_dlg"))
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
            self.book_cb.addItem(
                f"#{b['book_id']} - {b['title']} [{b['stock']}]",
                int(b["book_id"]),
            )

        self.member_cb = QComboBox()
        _setup_searchable_combo(self.member_cb)
        for m in queries.list_members():
            self.member_cb.addItem(
                f"#{m['member_id']} - {m['full_name']} ({gval(m['status'])})",
                int(m["member_id"]),
            )
        _reset_combo_cursor(self.book_cb)
        _reset_combo_cursor(self.member_cb)

        exp_row = QHBoxLayout()
        exp_row.setSpacing(8)
        self.custom_exp_chk = ModernCheckBox(gt("use_custom_date"))
        self.exp_date_edit = QDateEdit()
        self.exp_date_edit.setCalendarPopup(True)
        self.exp_date_edit.setDisplayFormat("yyyy-MM-dd")
        self.exp_date_edit.setDate(QDate.currentDate().addDays(7))
        self.exp_date_edit.setEnabled(False)
        self.custom_exp_chk.toggled.connect(self.exp_date_edit.setEnabled)
        exp_row.addWidget(self.custom_exp_chk)
        exp_row.addWidget(self.exp_date_edit, 1)

        form.addRow(self._lbl(gt("co_f_book") + " *"), self.book_cb)
        form.addRow(self._lbl(gt("co_f_member") + " *"), self.member_cb)
        form.addRow(self._lbl(gt("res_f_exp")), exp_row)
        root.addWidget(card)

        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton(gt("btn_cancel"))
        cancel_btn.setAutoDefault(False)
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton(btn_label(gt("res_btn_add")))
        save_btn.setObjectName("PrimaryBtn")
        save_btn.setDefault(True)
        save_btn.setIcon(fa_icon("calendar-plus", "#FAF7F0", 13))
        save_btn.clicked.connect(self._on_save)
        btns.addWidget(cancel_btn)
        btns.addWidget(save_btn)
        root.addLayout(btns)

    @staticmethod
    def _lbl(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("FieldLabel")
        return lbl

    def _on_save(self) -> None:
        try:
            bid = _resolve_combo_id(self.book_cb, gt("co_f_book"))
            mid = _resolve_combo_id(self.member_cb, gt("co_f_member"))
            exp_str = (
                self.exp_date_edit.date().toString("yyyy-MM-dd")
                if self.custom_exp_chk.isChecked()
                else ""
            )
            res = queries.add_reservation(
                book_id=bid,
                member_id=mid,
                expiry_date=exp_str,
            )
            self.saved = True
            show_info(
                self,
                gt("res_added_t"),
                gt(
                    "res_added_m",
                    id=res["reservation_id"],
                    member=res["member_name"],
                    book=res["book_title"],
                    exp=res["expiry_date"],
                ),
            )
            self.accept()
        except ValueError as err:
            show_warning(self, gt("err_val_title"), str(err))
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))


class EditReservationDialog(AnimatedDialog):
    # Rezervasyon durumu ve bitiş tarihi güncelleme penceresi (UPDATE reservations)

    def __init__(self, res_row: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.res_row = res_row
        self.saved = False
        self.setModal(True)
        self.setFixedWidth(450)
        self.setWindowTitle(gt("res_edit_dlg", id=res_row["reservation_id"]))

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        heading = QLabel(gt("res_edit_dlg", id=res_row["reservation_id"]))
        heading.setFont(serif_font(18, QFont.Weight.Bold))
        root.addWidget(heading)

        info_lbl = QLabel(f"{res_row['book_title']}  •  {res_row['member_name']}")
        info_lbl.setObjectName("MutedText")
        info_lbl.setWordWrap(True)
        root.addWidget(info_lbl)

        card = QFrame()
        card.setObjectName("Card")
        form = QFormLayout(card)
        form.setContentsMargins(18, 16, 18, 16)
        form.setSpacing(11)

        self.status_cb = QComboBox()
        for raw_s in queries.VALID_RESERVATION_STATUSES:
            self.status_cb.addItem(gval(raw_s), raw_s)
        s_idx = self.status_cb.findData(res_row["status"])
        if s_idx >= 0:
            self.status_cb.setCurrentIndex(s_idx)

        self.exp_date_edit = QDateEdit()
        self.exp_date_edit.setCalendarPopup(True)
        self.exp_date_edit.setDisplayFormat("yyyy-MM-dd")
        parsed_d = QDate.fromString(res_row["expiry_date"], "yyyy-MM-dd")
        self.exp_date_edit.setDate(parsed_d if parsed_d.isValid() else QDate.currentDate().addDays(7))

        lbl_s = QLabel(gt("res_f_status") + " *")
        lbl_s.setObjectName("FieldLabel")
        lbl_e = QLabel(gt("res_f_exp") + " *")
        lbl_e.setObjectName("FieldLabel")

        form.addRow(lbl_s, self.status_cb)
        form.addRow(lbl_e, self.exp_date_edit)
        root.addWidget(card)

        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton(gt("btn_cancel"))
        cancel_btn.setAutoDefault(False)
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton(gt("btn_save"))
        save_btn.setObjectName("PrimaryBtn")
        save_btn.setDefault(True)
        save_btn.setIcon(fa_icon("check", "#FAF7F0", 13))
        save_btn.clicked.connect(self._on_save)
        btns.addWidget(cancel_btn)
        btns.addWidget(save_btn)
        root.addLayout(btns)

    def _on_save(self) -> None:
        try:
            updated = queries.update_reservation_manual(
                reservation_id=int(self.res_row["reservation_id"]),
                new_status=str(self.status_cb.currentData()),
                new_expiry_date=self.exp_date_edit.date().toString("yyyy-MM-dd"),
            )
            self.saved = True
            if updated:
                show_info(
                    self,
                    gt("res_added_t"),
                    gt(
                        "res_updated_m",
                        id=updated["reservation_id"],
                        status=gval(updated["status"]),
                        exp=updated["expiry_date"],
                    ),
                )
            self.accept()
        except ValueError as err:
            show_warning(self, gt("err_val_title"), str(err))
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))


class EditFineDialog(AnimatedDialog):
    # Ceza tutarı ve ödeme durumu güncelleme penceresi (UPDATE fines)

    def __init__(self, fine_row: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.fine_row = fine_row
        self.saved = False
        self.setModal(True)
        self.setFixedWidth(440)
        self.setWindowTitle(gt("fine_edit_dlg", id=fine_row["fine_id"]))

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        heading = QLabel(gt("fine_edit_dlg", id=fine_row["fine_id"]))
        heading.setFont(serif_font(18, QFont.Weight.Bold))
        root.addWidget(heading)

        info_lbl = QLabel(f"Loan #{fine_row['loan_id']} • {fine_row['member_name']} ({fine_row['book_title']})")
        info_lbl.setObjectName("MutedText")
        info_lbl.setWordWrap(True)
        root.addWidget(info_lbl)

        card = QFrame()
        card.setObjectName("Card")
        form = QFormLayout(card)
        form.setContentsMargins(18, 16, 18, 16)
        form.setSpacing(11)

        self.amount_in = QLineEdit(f"{float(fine_row['amount']):.2f}")
        self.status_cb = QComboBox()
        for raw_s in queries.VALID_FINE_STATUSES:
            self.status_cb.addItem(gval(raw_s), raw_s)
        s_idx = self.status_cb.findData(fine_row["status"])
        if s_idx >= 0:
            self.status_cb.setCurrentIndex(s_idx)

        lbl_a = QLabel(gt("fine_f_amount") + " *")
        lbl_a.setObjectName("FieldLabel")
        lbl_s = QLabel(gt("fine_f_status") + " *")
        lbl_s.setObjectName("FieldLabel")

        form.addRow(lbl_a, self.amount_in)
        form.addRow(lbl_s, self.status_cb)
        root.addWidget(card)

        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton(gt("btn_cancel"))
        cancel_btn.setAutoDefault(False)
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton(gt("btn_save"))
        save_btn.setObjectName("PrimaryBtn")
        save_btn.setDefault(True)
        save_btn.setIcon(fa_icon("check", "#FAF7F0", 13))
        save_btn.clicked.connect(self._on_save)
        btns.addWidget(cancel_btn)
        btns.addWidget(save_btn)
        root.addLayout(btns)

    def _on_save(self) -> None:
        try:
            updated = queries.update_fine_manual(
                fine_id=int(self.fine_row["fine_id"]),
                new_status=str(self.status_cb.currentData()),
                new_amount=self.amount_in.text(),
            )
            self.saved = True
            if updated:
                show_info(
                    self,
                    gt("fine_updated_t"),
                    gt(
                        "fine_updated_m",
                        id=updated["fine_id"],
                        status=gval(updated["status"]),
                        amt=updated["amount"],
                        paid=updated["paid_date"],
                    ),
                )
            self.accept()
        except ValueError as err:
            show_warning(self, gt("err_val_title"), str(err))
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))


class ReservationsFinesTab(QWidget):
    # Sekmeli alt görünümle Rezervasyonlar ve Gecikme Cezaları çalışma alanı

    def __init__(
        self,
        global_refresh_cb: Callable[[], None],
        is_manager: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.global_refresh_cb = global_refresh_cb
        self.is_manager = is_manager
        self._updating_filters = False
        self._res_cache: dict[int, dict] = {}
        self._fine_cache: dict[int, dict] = {}
        self._build_ui()
        self.retranslate_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)

        # Üst Başlık + Alt Sekme Seçici + Auto-Sync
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

        self.btn_sync = QPushButton()
        self.btn_sync.setObjectName("WarnBtn")
        self.btn_sync.setIcon(fa_icon("bolt", "#FAF7F0", 13))
        self.btn_sync.setIconSize(QSize(14, 14))
        self.btn_sync.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_sync.clicked.connect(self._on_auto_sync)
        header_row.addWidget(self.btn_sync)
        root.addLayout(header_row)

        # Sekme Geçiş Çubuğu (Reservations Queue | Overdue Fines Ledger)
        switch_row = QHBoxLayout()
        switch_row.setSpacing(8)
        self.seg_group = QButtonGroup(self)
        self.seg_group.setExclusive(True)

        self.btn_seg_res = QPushButton()
        self.btn_seg_res.setCheckable(True)
        self.btn_seg_res.setChecked(True)
        self.btn_seg_res.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_seg_res.clicked.connect(lambda: self._switch_subpage(0))

        self.btn_seg_fines = QPushButton()
        self.btn_seg_fines.setCheckable(True)
        self.btn_seg_fines.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_seg_fines.clicked.connect(lambda: self._switch_subpage(1))

        self.seg_group.addButton(self.btn_seg_res, 0)
        self.seg_group.addButton(self.btn_seg_fines, 1)
        self._apply_segment_styles()

        switch_row.addWidget(self.btn_seg_res)
        switch_row.addWidget(self.btn_seg_fines)
        switch_row.addStretch()
        root.addLayout(switch_row)

        self.sub_stack = QStackedWidget()
        self.sub_stack.addWidget(self._build_reservations_page())
        self.sub_stack.addWidget(self._build_fines_page())
        root.addWidget(self.sub_stack, 1)

    def _apply_segment_styles(self) -> None:
        is_res = self.btn_seg_res.isChecked()
        self.btn_seg_res.setStyleSheet(segment_button_style(is_res))
        self.btn_seg_res.setIcon(fa_icon("bookmark", "#5B4431" if is_res else "#8A7D70", 14))
        self.btn_seg_fines.setStyleSheet(segment_button_style(not is_res))
        self.btn_seg_fines.setIcon(fa_icon("coins", "#8A7D70" if is_res else "#B34B3E", 14))

    def _switch_subpage(self, index: int) -> None:
        self._apply_segment_styles()
        self.sub_stack.setCurrentIndex(index)
        fade_in_widget(self.sub_stack.currentWidget(), duration_ms=170)

    def _build_reservations_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        # Arama & Filtre Satırı (Tam genişlikte ferah arama çubuğu)
        f_card = QFrame()
        f_card.setObjectName("Card")
        f_outer = QVBoxLayout(f_card)
        f_outer.setContentsMargins(14, 10, 14, 10)
        f_outer.setSpacing(8)

        f_top = QHBoxLayout()
        f_top.setSpacing(10)

        self.res_search_in = QLineEdit()
        self.res_search_in.setClearButtonEnabled(True)
        self.res_search_in.addAction(
            fa_icon("magnifying-glass", "#6E655B", 13),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        self.res_search_in.textChanged.connect(self._on_filter_changed)

        self.res_status_cb = QComboBox()
        self.res_status_cb.setMinimumWidth(175)
        self.res_status_cb.currentIndexChanged.connect(self._on_filter_changed)

        self.btn_res_clear = QPushButton()
        self.btn_res_clear.setIcon(fa_icon("filter-circle-xmark", "#544B42", 13))
        self.btn_res_clear.clicked.connect(self._on_clear_res_filters)

        f_top.addWidget(self.res_search_in, 1)
        f_top.addWidget(self.res_status_cb)
        f_top.addWidget(self.btn_res_clear)

        act_row = QHBoxLayout()
        act_row.setSpacing(8)

        self.btn_res_add = QPushButton()
        self.btn_res_add.setObjectName("PrimaryBtn")
        self.btn_res_add.setIcon(fa_icon("calendar-plus", "#FAF7F0", 13))
        self.btn_res_add.clicked.connect(self._on_add_res)

        self.btn_res_edit = QPushButton()
        self.btn_res_edit.setIcon(fa_icon("pen-to-square", "#5B4431", 13))
        self.btn_res_edit.clicked.connect(self._on_edit_res)

        self.btn_res_cancel = QPushButton()
        self.btn_res_cancel.setIcon(fa_icon("circle-xmark", "#B34B3E", 13))
        self.btn_res_cancel.clicked.connect(self._on_cancel_res)

        self.btn_res_del = QPushButton()
        self.btn_res_del.setObjectName("DangerBtn")
        self.btn_res_del.setIcon(fa_icon("trash-can", "#FAF7F0", 13))
        self.btn_res_del.clicked.connect(self._on_del_res)

        for w in (
            self.btn_res_clear,
            self.btn_res_add,
            self.btn_res_edit,
            self.btn_res_cancel,
            self.btn_res_del,
        ):
            w.setCursor(Qt.CursorShape.PointingHandCursor)
            w.setIconSize(QSize(14, 14))

        act_row.addWidget(self.btn_res_add)
        act_row.addWidget(self.btn_res_edit)
        act_row.addWidget(self.btn_res_cancel)
        act_row.addWidget(self.btn_res_del)
        self.btn_res_del.setVisible(self.is_manager)
        act_row.addStretch()

        f_outer.addLayout(f_top)
        f_outer.addLayout(act_row)
        lay.addWidget(f_card)

        t_card = QFrame()
        t_card.setObjectName("Card")
        t_lay = QVBoxLayout(t_card)
        t_lay.setContentsMargins(12, 12, 12, 12)
        t_lay.setSpacing(8)
        self.res_table = make_table(7, stretch_cols=(2, 3))
        enable_checkbox_column(self.res_table)
        self.res_table.cellDoubleClicked.connect(self._on_res_double_clicked)
        attach_context_menu(self.res_table, self._build_res_menu)

        self.res_sel_bar = TableSelectionBar(self.res_table)
        self.res_sel_bar.add_bulk_action(
            "sel_bulk_cancel", "circle-xmark", self._on_bulk_cancel_res, "", "#B34B3E"
        )
        if self.is_manager:
            self.res_sel_bar.add_bulk_action(
                "sel_bulk_del", "trash-can", self._on_bulk_del_res, "DangerBtn", "#FFFFFF"
            )
        t_lay.addWidget(self.res_sel_bar)
        t_lay.addWidget(self.res_table, 1)
        lay.addWidget(t_card, 1)
        return page

    def _build_fines_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        f_card = QFrame()
        f_card.setObjectName("Card")
        f_outer = QVBoxLayout(f_card)
        f_outer.setContentsMargins(14, 10, 14, 10)
        f_outer.setSpacing(8)

        f_top = QHBoxLayout()
        f_top.setSpacing(10)

        self.fine_search_in = QLineEdit()
        self.fine_search_in.setClearButtonEnabled(True)
        self.fine_search_in.addAction(
            fa_icon("magnifying-glass", "#6E655B", 13),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        self.fine_search_in.textChanged.connect(self._on_filter_changed)

        self.fine_status_cb = QComboBox()
        self.fine_status_cb.setMinimumWidth(175)
        self.fine_status_cb.currentIndexChanged.connect(self._on_filter_changed)

        self.btn_fine_clear = QPushButton()
        self.btn_fine_clear.setIcon(fa_icon("filter-circle-xmark", "#544B42", 13))
        self.btn_fine_clear.clicked.connect(self._on_clear_fine_filters)

        f_top.addWidget(self.fine_search_in, 1)
        f_top.addWidget(self.fine_status_cb)
        f_top.addWidget(self.btn_fine_clear)

        act_row = QHBoxLayout()
        act_row.setSpacing(8)

        self.btn_fine_pay = QPushButton()
        self.btn_fine_pay.setObjectName("SuccessBtn")
        self.btn_fine_pay.setIcon(fa_icon("money-bill-wave", "#FAF7F0", 13))
        self.btn_fine_pay.clicked.connect(lambda: self._on_quick_fine_status("Paid"))

        self.btn_fine_waive = QPushButton()
        self.btn_fine_waive.setObjectName("WarnBtn")
        self.btn_fine_waive.setIcon(fa_icon("hand-holding-dollar", "#FAF7F0", 13))
        self.btn_fine_waive.clicked.connect(lambda: self._on_quick_fine_status("Waived"))

        self.btn_fine_edit = QPushButton()
        self.btn_fine_edit.setIcon(fa_icon("pen-to-square", "#5B4431", 13))
        self.btn_fine_edit.clicked.connect(self._on_edit_fine)

        self.btn_fine_del = QPushButton()
        self.btn_fine_del.setObjectName("DangerBtn")
        self.btn_fine_del.setIcon(fa_icon("trash-can", "#FAF7F0", 13))
        self.btn_fine_del.clicked.connect(self._on_del_fine)

        for w in (
            self.btn_fine_clear,
            self.btn_fine_pay,
            self.btn_fine_waive,
            self.btn_fine_edit,
            self.btn_fine_del,
        ):
            w.setCursor(Qt.CursorShape.PointingHandCursor)
            w.setIconSize(QSize(14, 14))

        act_row.addWidget(self.btn_fine_pay)
        act_row.addWidget(self.btn_fine_waive)
        act_row.addWidget(self.btn_fine_edit)
        act_row.addWidget(self.btn_fine_del)
        self.btn_fine_waive.setVisible(self.is_manager)
        self.btn_fine_del.setVisible(self.is_manager)
        act_row.addStretch()

        f_outer.addLayout(f_top)
        f_outer.addLayout(act_row)
        lay.addWidget(f_card)

        t_card = QFrame()
        t_card.setObjectName("Card")
        t_lay = QVBoxLayout(t_card)
        t_lay.setContentsMargins(12, 12, 12, 12)
        t_lay.setSpacing(8)
        self.fine_table = make_table(9, stretch_cols=(3, 4))
        enable_checkbox_column(self.fine_table)
        self.fine_table.cellDoubleClicked.connect(self._on_fine_double_clicked)
        attach_context_menu(self.fine_table, self._build_fine_menu)

        self.fine_sel_bar = TableSelectionBar(self.fine_table)
        self.fine_sel_bar.add_bulk_action(
            "sel_bulk_pay", "money-bill-wave", lambda ids: self._on_bulk_fine_status(ids, "Paid"), "SuccessBtn", "#FFFFFF"
        )
        if self.is_manager:
            self.fine_sel_bar.add_bulk_action(
                "sel_bulk_waive", "hand-holding-dollar", lambda ids: self._on_bulk_fine_status(ids, "Waived"), "WarnBtn", "#FFFFFF"
            )
            self.fine_sel_bar.add_bulk_action(
                "sel_bulk_del", "trash-can", self._on_bulk_del_fines, "DangerBtn", "#FFFFFF"
            )
        t_lay.addWidget(self.fine_sel_bar)
        t_lay.addWidget(self.fine_table, 1)
        lay.addWidget(t_card, 1)
        return page

    def _build_res_menu(self, menu: QMenu) -> None:
        add_menu_action(menu, gt("res_btn_edit"), fa_icon("pen-to-square", "#5B4431", 13), self._on_edit_res)
        add_menu_action(menu, gt("res_btn_cancel_st"), fa_icon("circle-xmark", "#B34B3E", 13), self._on_cancel_res)
        if self.is_manager:
            menu.addSeparator()
            add_menu_action(menu, gt("res_btn_del"), fa_icon("trash-can", "#B34B3E", 13), self._on_del_res)

    def _build_fine_menu(self, menu: QMenu) -> None:
        add_menu_action(menu, gt("fine_btn_pay"), fa_icon("money-bill-wave", "#447454", 13), lambda: self._on_quick_fine_status("Paid"))
        if self.is_manager:
            add_menu_action(menu, gt("fine_btn_waive"), fa_icon("hand-holding-dollar", "#B08247", 13), lambda: self._on_quick_fine_status("Waived"))
        add_menu_action(menu, gt("fine_btn_edit"), fa_icon("pen-to-square", "#5B4431", 13), self._on_edit_fine)
        if self.is_manager:
            menu.addSeparator()
            add_menu_action(menu, gt("fine_btn_del"), fa_icon("trash-can", "#B34B3E", 13), self._on_del_fine)

    def retranslate_ui(self) -> None:
        self._updating_filters = True
        prev_rs = self.res_status_cb.currentData() or "All"
        prev_fs = self.fine_status_cb.currentData() or "All"

        self.heading_lbl.setText(gt("rf_heading"))
        self.sub_lbl.setText(gt("rf_sub"))
        self.btn_sync.setText(btn_label(gt("qa_autosync")))

        self.res_search_in.setPlaceholderText(gt("res_search_ph"))
        self.btn_res_clear.setText(btn_label(gt("btn_clear_filters")))
        self.btn_res_add.setText(btn_label(gt("res_btn_add")))
        self.btn_res_edit.setText(btn_label(gt("res_btn_edit")))
        self.btn_res_cancel.setText(btn_label(gt("res_btn_cancel_st")))
        self.btn_res_del.setText(btn_label(gt("res_btn_del")))

        self.res_status_cb.clear()
        self.res_status_cb.addItem(gt("res_status_all"), "All")
        for raw_s in queries.VALID_RESERVATION_STATUSES:
            self.res_status_cb.addItem(gval(raw_s), raw_s)
        idx_r = self.res_status_cb.findData(prev_rs)
        if idx_r >= 0:
            self.res_status_cb.setCurrentIndex(idx_r)

        self.res_table.setHorizontalHeaderLabels(
            [
                "",
                gt("col_res_id"),
                gt("col_title"),
                gt("col_member"),
                gt("col_res_date"),
                gt("col_exp_date"),
                gt("col_status"),
            ]
        )
        self.res_sel_bar.retranslate_ui()

        self.fine_search_in.setPlaceholderText(gt("fine_search_ph"))
        self.btn_fine_clear.setText(btn_label(gt("btn_clear_filters")))
        self.btn_fine_pay.setText(btn_label(gt("fine_btn_pay")))
        self.btn_fine_waive.setText(btn_label(gt("fine_btn_waive")))
        self.btn_fine_edit.setText(btn_label(gt("fine_btn_edit")))
        self.btn_fine_del.setText(btn_label(gt("fine_btn_del")))

        self.fine_status_cb.clear()
        self.fine_status_cb.addItem(gt("fine_status_all"), "All")
        for raw_s in queries.VALID_FINE_STATUSES:
            self.fine_status_cb.addItem(gval(raw_s), raw_s)
        idx_f = self.fine_status_cb.findData(prev_fs)
        if idx_f >= 0:
            self.fine_status_cb.setCurrentIndex(idx_f)

        self.fine_table.setHorizontalHeaderLabels(
            [
                "",
                gt("col_fine_id"),
                gt("col_loan_id"),
                gt("col_member"),
                gt("col_title"),
                gt("col_amount"),
                gt("col_issued"),
                gt("col_paid"),
                gt("col_status"),
            ]
        )
        self.fine_sel_bar.retranslate_ui()

        self._updating_filters = False
        self.refresh_data()

    def _on_filter_changed(self) -> None:
        if not self._updating_filters:
            self.refresh_data()

    def _on_clear_res_filters(self) -> None:
        self._updating_filters = True
        self.res_search_in.clear()
        self.res_status_cb.setCurrentIndex(0)
        self._updating_filters = False
        self.refresh_data()

    def _on_clear_fine_filters(self) -> None:
        self._updating_filters = True
        self.fine_search_in.clear()
        self.fine_status_cb.setCurrentIndex(0)
        self._updating_filters = False
        self.refresh_data()

    def refresh_data(self) -> None:
        try:
            r_rows = queries.search_reservations(
                keyword=self.res_search_in.text().strip(),
                status=self.res_status_cb.currentData() or "All",
            )
            self._res_cache = {int(r["reservation_id"]): r for r in r_rows}

            f_rows = queries.search_fines(
                keyword=self.fine_search_in.text().strip(),
                status=self.fine_status_cb.currentData() or "All",
            )
            self._fine_cache = {int(f["fine_id"]): f for f in f_rows}

            self.btn_seg_res.setText(btn_label(gt("rf_tab_res", cnt=len(r_rows))))
            self.btn_seg_fines.setText(btn_label(gt("rf_tab_fines", cnt=len(f_rows))))

            self.res_table.setSortingEnabled(False)
            self.res_table.setRowCount(len(r_rows))
            self.res_sel_bar.clear_rows()
            for idx, r in enumerate(r_rows):
                rid = int(r["reservation_id"])
                self.res_sel_bar.attach_row_checkbox(idx, rid)
                self.res_table.setItem(
                    idx,
                    1,
                    make_item(f"#{rid}", Qt.AlignmentFlag.AlignCenter, bold=True, user_data=rid),
                )
                self.res_table.setItem(idx, 2, make_item(r["book_title"], bold=True, serif=True))
                self.res_table.setItem(idx, 3, make_item(r["member_name"]))
                self.res_table.setItem(
                    idx,
                    4,
                    make_item(r["reservation_date"], Qt.AlignmentFlag.AlignCenter),
                )
                self.res_table.setItem(
                    idx,
                    5,
                    make_item(r["expiry_date"], Qt.AlignmentFlag.AlignCenter),
                )
                self.res_table.setItem(idx, 6, make_status_item(r["status"]))
            self.res_table.setSortingEnabled(True)
            self.res_table.sortByColumn(1, Qt.SortOrder.AscendingOrder)

            self.fine_table.setSortingEnabled(False)
            self.fine_table.setRowCount(len(f_rows))
            self.fine_sel_bar.clear_rows()
            for idx, f in enumerate(f_rows):
                fid = int(f["fine_id"])
                amt = float(f["amount"])
                self.fine_sel_bar.attach_row_checkbox(idx, fid)
                self.fine_table.setItem(
                    idx,
                    1,
                    make_item(f"#{fid}", Qt.AlignmentFlag.AlignCenter, bold=True, user_data=fid),
                )
                self.fine_table.setItem(
                    idx,
                    2,
                    make_item(
                        f"#{f['loan_id']}",
                        Qt.AlignmentFlag.AlignCenter,
                        user_data=int(f["loan_id"]),
                    ),
                )
                self.fine_table.setItem(idx, 3, make_item(f["member_name"], bold=True))
                self.fine_table.setItem(idx, 4, make_item(f["book_title"], serif=True))
                amt_color = "#B34B3E" if f["status"] == "Unpaid" else "#447454"
                self.fine_table.setItem(
                    idx,
                    5,
                    make_item(
                        f"${amt:.2f}",
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                        bold=True,
                        color_hex=amt_color,
                        user_data=amt,
                    ),
                )
                self.fine_table.setItem(
                    idx,
                    6,
                    make_item(f["issued_date"], Qt.AlignmentFlag.AlignCenter),
                )
                self.fine_table.setItem(
                    idx,
                    7,
                    make_item(f["paid_date"], Qt.AlignmentFlag.AlignCenter),
                )
                self.fine_table.setItem(idx, 8, make_status_item(f["status"]))
            self.fine_table.setSortingEnabled(True)
            self.fine_table.sortByColumn(1, Qt.SortOrder.AscendingOrder)
        except (ValueError, DatabaseError) as err:
            show_error(self, gt("err_db_title"), str(err))

    def _on_res_double_clicked(self, row: int, _col: int) -> None:
        self.res_sel_bar.select_only_row(row)
        self._on_edit_res()

    def _on_fine_double_clicked(self, row: int, _col: int) -> None:
        self.fine_sel_bar.select_only_row(row)
        self._on_edit_fine()

    def _selected_single_res(self) -> dict | None:
        rid = self.res_sel_bar.require_single_id(self)
        if rid is None:
            return None
        return self._res_cache.get(rid)

    def _selected_single_fine(self) -> dict | None:
        fid = self.fine_sel_bar.require_single_id(self)
        if fid is None:
            return None
        return self._fine_cache.get(fid)

    def _on_bulk_cancel_res(self, ids: list[int]) -> None:
        if not ids:
            return
        ok, fail = 0, 0
        for rid in ids:
            try:
                queries.update_reservation_manual(rid, new_status="Cancelled")
                ok += 1
            except (ValueError, DatabaseError):
                fail += 1
        self.global_refresh_cb()
        msg = gt("sel_bulk_partial_m", ok=ok, fail=fail) if fail else gt("sel_bulk_done_m", ok=ok)
        show_info(self, gt("sel_bulk_done_t"), msg)

    def _on_bulk_del_res(self, ids: list[int]) -> None:
        if not ids or not ask_confirm(self, gt("res_del_t"), f"{gt('sel_bulk_del')} ({len(ids)})?"):
            return
        ok, fail = 0, 0
        for rid in ids:
            try:
                queries.delete_reservation(rid)
                ok += 1
            except DatabaseError:
                fail += 1
        self.global_refresh_cb()
        msg = gt("sel_bulk_partial_m", ok=ok, fail=fail) if fail else gt("sel_bulk_done_m", ok=ok)
        show_info(self, gt("sel_bulk_done_t"), msg)

    def _on_bulk_fine_status(self, ids: list[int], new_status: str) -> None:
        if not ids:
            return
        ok, fail = 0, 0
        for fid in ids:
            try:
                queries.update_fine_manual(fid, new_status=new_status)
                ok += 1
            except (ValueError, DatabaseError):
                fail += 1
        self.global_refresh_cb()
        msg = gt("sel_bulk_partial_m", ok=ok, fail=fail) if fail else gt("sel_bulk_done_m", ok=ok)
        show_info(self, gt("sel_bulk_done_t"), msg)

    def _on_bulk_del_fines(self, ids: list[int]) -> None:
        if not ids or not ask_confirm(self, gt("fine_del_t"), f"{gt('sel_bulk_del')} ({len(ids)})?"):
            return
        ok, fail = 0, 0
        for fid in ids:
            try:
                queries.delete_fine(fid)
                ok += 1
            except DatabaseError:
                fail += 1
        self.global_refresh_cb()
        msg = gt("sel_bulk_partial_m", ok=ok, fail=fail) if fail else gt("sel_bulk_done_m", ok=ok)
        show_info(self, gt("sel_bulk_done_t"), msg)

    def _on_add_res(self) -> None:
        dlg = AddReservationDialog(self)
        if dlg.exec() and dlg.saved:
            self.global_refresh_cb()

    def _on_edit_res(self) -> None:
        r = self._selected_single_res()
        if r is None:
            return
        dlg = EditReservationDialog(r, self)
        if dlg.exec() and dlg.saved:
            self.global_refresh_cb()

    def _on_cancel_res(self) -> None:
        ids = self.res_sel_bar.require_ids(self)
        if not ids:
            return
        if len(ids) > 1:
            self._on_bulk_cancel_res(ids)
            return
        r = self._res_cache.get(ids[0])
        if r is None:
            return
        try:
            queries.update_reservation_manual(int(r["reservation_id"]), new_status="Cancelled")
            self.global_refresh_cb()
        except (ValueError, DatabaseError) as err:
            show_error(self, gt("err_db_title"), str(err))

    def _on_del_res(self) -> None:
        ids = self.res_sel_bar.require_ids(self)
        if not ids:
            return
        if len(ids) > 1:
            self._on_bulk_del_res(ids)
            return
        r = self._res_cache.get(ids[0])
        if r is None:
            return
        if not ask_confirm(
            self,
            gt("res_del_t"),
            gt(
                "res_del_m",
                id=r["reservation_id"],
                book=r["book_title"],
                member=r["member_name"],
            ),
        ):
            return
        try:
            queries.delete_reservation(int(r["reservation_id"]))
            self.global_refresh_cb()
            show_info(self, gt("res_del_t"), gt("res_deleted_m", id=r["reservation_id"]))
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))

    def _on_quick_fine_status(self, new_status: str) -> None:
        ids = self.fine_sel_bar.require_ids(self)
        if not ids:
            return
        if len(ids) > 1:
            self._on_bulk_fine_status(ids, new_status)
            return
        f = self._fine_cache.get(ids[0])
        if f is None:
            return
        try:
            updated = queries.update_fine_manual(int(f["fine_id"]), new_status=new_status)
            self.global_refresh_cb()
            if updated:
                show_info(
                    self,
                    gt("fine_updated_t"),
                    gt(
                        "fine_updated_m",
                        id=updated["fine_id"],
                        status=gval(updated["status"]),
                        amt=updated["amount"],
                        paid=updated["paid_date"],
                    ),
                )
        except (ValueError, DatabaseError) as err:
            show_error(self, gt("err_db_title"), str(err))

    def _on_edit_fine(self) -> None:
        f = self._selected_single_fine()
        if f is None:
            return
        dlg = EditFineDialog(f, self)
        if dlg.exec() and dlg.saved:
            self.global_refresh_cb()

    def _on_del_fine(self) -> None:
        ids = self.fine_sel_bar.require_ids(self)
        if not ids:
            return
        if len(ids) > 1:
            self._on_bulk_del_fines(ids)
            return
        f = self._fine_cache.get(ids[0])
        if f is None:
            return
        if not ask_confirm(
            self,
            gt("fine_del_t"),
            gt(
                "fine_del_m",
                id=f["fine_id"],
                amt=float(f["amount"]),
                member=f["member_name"],
            ),
        ):
            return
        try:
            queries.delete_fine(int(f["fine_id"]))
            self.global_refresh_cb()
            show_info(self, gt("fine_del_t"), gt("fine_deleted_m", id=f["fine_id"]))
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))

    def _on_auto_sync(self) -> None:
        try:
            res = queries.auto_sync_reservations_and_fines()
            self.global_refresh_cb()
            show_info(
                self,
                gt("sync_done_t"),
                gt(
                    "sync_done_m",
                    exp=res["expired_reservations"],
                    ovd=res["overdue_marked"],
                    fines=res["fines_synced"],
                ),
            )
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))
