# Üye yönetimi, YYTNNN sicil kartı ve CRUD işlemleri

from typing import Callable

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from src import queries
from src.database import DatabaseError
from src.gui.animations import AnimatedDialog
from src.gui.i18n import gt, gval
from src.gui.icons import fa_icon, serif_font
from src.gui.theme import (
    STATUS_FG_COLORS,
    add_menu_action,
    ask_confirm,
    attach_context_menu,
    make_item,
    make_status_item,
    make_table,
    show_error,
    show_info,
    show_warning,
)


class MemberFormDialog(AnimatedDialog):
    # Üye kaydetme (YYTNNN) ve düzenleme (ON UPDATE CASCADE) modal formu

    def __init__(self, member: dict | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.member = member
        self.saved = False
        self.setModal(True)
        self.setFixedWidth(480)
        self.setWindowTitle(
            gt("mem_dlg_edit", id=member["member_id"]) if member else gt("mem_dlg_add")
        )
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        heading = QLabel(
            gt("mem_dlg_edit", id=self.member["member_id"])
            if self.member
            else gt("mem_dlg_add")
        )
        heading.setFont(serif_font(19, QFont.Weight.Bold))
        root.addWidget(heading)

        card = QFrame()
        card.setObjectName("Card")
        form = QFormLayout(card)
        form.setContentsMargins(18, 16, 18, 16)
        form.setSpacing(11)

        self.fname_in = QLineEdit()
        self.lname_in = QLineEdit()
        self.email_in = QLineEdit()
        self.email_in.setPlaceholderText("reader@university.edu")
        self.phone_in = QLineEdit()
        self.phone_in.setPlaceholderText("+90-532-...")

        self.tier_cb = QComboBox()
        for raw_tier in queries.VALID_TIERS:
            self.tier_cb.addItem(gval(raw_tier), raw_tier)

        self.status_cb = QComboBox()
        for raw_st in queries.VALID_STATUSES:
            self.status_cb.addItem(gval(raw_st), raw_st)

        form.addRow(self._lbl(gt("mem_f_fname") + " *"), self.fname_in)
        form.addRow(self._lbl(gt("mem_f_lname") + " *"), self.lname_in)
        form.addRow(self._lbl(gt("mem_f_email") + " *"), self.email_in)
        form.addRow(self._lbl(gt("mem_f_phone")), self.phone_in)
        form.addRow(self._lbl(gt("mem_f_tier") + " *"), self.tier_cb)

        if self.member is not None:
            form.addRow(self._lbl(gt("mem_f_status") + " *"), self.status_cb)

            self.fname_in.setText(self.member["first_name"])
            self.lname_in.setText(self.member["last_name"])
            self.email_in.setText(self.member["email"])
            phone_val = self.member.get("phone") or ""
            self.phone_in.setText("" if phone_val == "-" else phone_val)

            t_idx = self.tier_cb.findData(self.member["membership_tier"])
            if t_idx >= 0:
                self.tier_cb.setCurrentIndex(t_idx)

            s_idx = self.status_cb.findData(self.member["status"])
            if s_idx >= 0:
                self.status_cb.setCurrentIndex(s_idx)

            hint = QLabel(gt("mem_cascade_hint"))
            hint.setObjectName("MutedText")
            hint.setWordWrap(True)
            form.addRow("", hint)

        root.addWidget(card)

        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton(gt("btn_cancel"))
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton(gt("btn_save"))
        save_btn.setObjectName("PrimaryBtn")
        save_btn.setIcon(fa_icon("check", "#FAF7F0", 13))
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
        tier_val = str(self.tier_cb.currentData())
        try:
            if self.member is None:
                new_id = queries.add_member(
                    first_name=self.fname_in.text(),
                    last_name=self.lname_in.text(),
                    email=self.email_in.text(),
                    phone=self.phone_in.text(),
                    tier=tier_val,
                )
                self.saved = True
                full_name = f"{self.fname_in.text().strip()} {self.lname_in.text().strip()}"
                show_info(
                    self,
                    gt("mem_added_t"),
                    gt("mem_added_m", name=full_name, id=new_id),
                )
                self.accept()
            else:
                if not self.fname_in.text().strip() or not self.lname_in.text().strip():
                    raise ValueError("First name and last name cannot be empty.")
                updated = queries.update_member(
                    member_id=int(self.member["member_id"]),
                    first_name=self.fname_in.text(),
                    last_name=self.lname_in.text(),
                    email=self.email_in.text(),
                    phone=self.phone_in.text(),
                    membership_tier=tier_val,
                    status=str(self.status_cb.currentData()),
                )
                self.saved = True
                if updated:
                    if updated["id_changed"]:
                        show_info(
                            self,
                            gt("mem_updated_t"),
                            gt(
                                "mem_cascade_m",
                                old_id=updated["old_member_id"],
                                new_id=updated["member_id"],
                            ),
                        )
                    else:
                        show_info(
                            self,
                            gt("mem_updated_t"),
                            gt(
                                "mem_updated_m",
                                id=updated["member_id"],
                                name=updated["full_name"],
                            ),
                        )
                self.accept()
        except ValueError as err:
            show_warning(self, gt("err_val_title"), str(err))
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))


class MembersTab(QWidget):
    # Üye rehberi, parametreli arama/filtreleme, sağ tarafta YYTNNN Sicil Kartı ve tam CRUD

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

        # Üst Başlık ve Buton Çubuğu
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

        self.btn_add = QPushButton()
        self.btn_add.setObjectName("PrimaryBtn")
        self.btn_add.setIcon(fa_icon("user-plus", "#FAF7F0", 13))
        self.btn_add.setIconSize(QSize(14, 14))
        self.btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add.clicked.connect(self._on_add_member)

        self.btn_edit = QPushButton()
        self.btn_edit.setIcon(fa_icon("user-pen", "#214234", 13))
        self.btn_edit.setIconSize(QSize(14, 14))
        self.btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_edit.clicked.connect(self._on_edit_member)

        self.btn_toggle = QPushButton()
        self.btn_toggle.setObjectName("WarnBtn")
        self.btn_toggle.setIcon(fa_icon("ban", "#FAF7F0", 13))
        self.btn_toggle.setIconSize(QSize(14, 14))
        self.btn_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle.clicked.connect(self._on_toggle_status)

        self.btn_del = QPushButton()
        self.btn_del.setObjectName("DangerBtn")
        self.btn_del.setIcon(fa_icon("user-xmark", "#FAF7F0", 13))
        self.btn_del.setIconSize(QSize(14, 14))
        self.btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_del.clicked.connect(self._on_delete_member)

        for b in (self.btn_add, self.btn_edit, self.btn_toggle, self.btn_del):
            header_row.addWidget(b)
        root.addLayout(header_row)

        # Parametreli Arama ve Tür/Durum Filtreleri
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

        self.tier_filter_cb = QComboBox()
        self.tier_filter_cb.setMinimumWidth(175)
        self.tier_filter_cb.currentIndexChanged.connect(self._on_filter_changed)

        self.status_filter_cb = QComboBox()
        self.status_filter_cb.setMinimumWidth(150)
        self.status_filter_cb.currentIndexChanged.connect(self._on_filter_changed)

        self.btn_clear = QPushButton()
        self.btn_clear.setIcon(fa_icon("filter-circle-xmark", "#544B42", 13))
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.clicked.connect(self._on_clear_filters)

        self.count_lbl = QLabel("0")
        self.count_lbl.setObjectName("CountBadge")

        f_row.addWidget(self.search_in, 1)
        f_row.addWidget(self.tier_filter_cb)
        f_row.addWidget(self.status_filter_cb)
        f_row.addWidget(self.btn_clear)
        f_row.addWidget(self.count_lbl)
        root.addWidget(filter_card)

        # Ana Gövde: Yeniden boyutlandırılabilir QSplitter (Tablo + Okuyucu Sicil Kartı)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        table_card = QFrame()
        table_card.setObjectName("Card")
        t_lay = QVBoxLayout(table_card)
        t_lay.setContentsMargins(12, 12, 12, 12)
        self.table = make_table(6, stretch_cols=(1, 2))
        self.table.itemSelectionChanged.connect(self._update_preview_card)
        self.table.itemDoubleClicked.connect(lambda _item: self._on_edit_member())
        attach_context_menu(self.table, self._build_context_menu)
        t_lay.addWidget(self.table, 1)

        # Sağ Sicil Önizleme Kartı
        self.preview_card = QFrame()
        self.preview_card.setObjectName("Card")
        self.preview_card.setMinimumWidth(275)
        self.preview_card.setMaximumWidth(380)
        p_lay = QVBoxLayout(self.preview_card)
        p_lay.setContentsMargins(18, 16, 18, 16)
        p_lay.setSpacing(10)

        self.card_title_lbl = QLabel()
        self.card_title_lbl.setObjectName("SectionTitle")

        self.p_id_badge = QLabel("—")
        self.p_id_badge.setFont(serif_font(22, QFont.Weight.Bold))
        self.p_id_badge.setStyleSheet("color: #214234;")

        self.p_formula_lbl = QLabel("")
        self.p_formula_lbl.setStyleSheet(
            "background-color: #EFE9DD; color: #574E44; border: 1px solid #D8CFC0; "
            "border-radius: 6px; padding: 5px 8px; font-size: 11px; font-weight: 600;"
        )
        self.p_formula_lbl.setWordWrap(True)

        self.p_name_lbl = QLabel("")
        self.p_name_lbl.setFont(serif_font(16, QFont.Weight.Bold))
        self.p_name_lbl.setWordWrap(True)

        self.p_meta_box = QFrame()
        self.p_meta_box.setObjectName("SubCard")
        m_lay = QVBoxLayout(self.p_meta_box)
        m_lay.setContentsMargins(12, 10, 12, 10)
        m_lay.setSpacing(6)
        self.p_email_lbl = QLabel("")
        self.p_email_lbl.setWordWrap(True)
        self.p_phone_lbl = QLabel("")
        self.p_tier_lbl = QLabel("")
        self.p_joined_lbl = QLabel("")
        self.p_status_lbl = QLabel("")
        for w in (
            self.p_email_lbl,
            self.p_phone_lbl,
            self.p_tier_lbl,
            self.p_joined_lbl,
            self.p_status_lbl,
        ):
            m_lay.addWidget(w)

        self.p_empty_lbl = QLabel()
        self.p_empty_lbl.setObjectName("MutedText")
        self.p_empty_lbl.setWordWrap(True)

        p_lay.addWidget(self.card_title_lbl)
        p_lay.addWidget(self.p_id_badge)
        p_lay.addWidget(self.p_formula_lbl)
        p_lay.addWidget(self.p_name_lbl)
        p_lay.addWidget(self.p_meta_box)
        p_lay.addWidget(self.p_empty_lbl)
        p_lay.addStretch()

        splitter.addWidget(table_card)
        splitter.addWidget(self.preview_card)
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 1)
        root.addWidget(splitter, 1)

    def _build_context_menu(self, menu: QMenu) -> None:
        add_menu_action(menu, gt("members_btn_edit"), fa_icon("user-pen", "#214234", 13), self._on_edit_member)
        add_menu_action(menu, gt("members_btn_toggle"), fa_icon("ban", "#9E6B25", 13), self._on_toggle_status)
        menu.addSeparator()
        add_menu_action(menu, gt("members_btn_del"), fa_icon("user-xmark", "#8E2F24", 13), self._on_delete_member)

    def retranslate_ui(self) -> None:
        self._updating_filters = True
        prev_tier = self.tier_filter_cb.currentData() or "All"
        prev_st = self.status_filter_cb.currentData() or "All"

        self.heading_lbl.setText(gt("members_heading"))
        self.sub_lbl.setText(gt("members_sub"))
        self.btn_add.setText(gt("members_btn_add"))
        self.btn_edit.setText(gt("members_btn_edit"))
        self.btn_toggle.setText(gt("members_btn_toggle"))
        self.btn_del.setText(gt("members_btn_del"))
        self.search_in.setPlaceholderText(gt("members_search_ph"))
        self.btn_clear.setText(gt("btn_clear_filters"))
        self.card_title_lbl.setText(gt("mem_card_heading"))
        self.p_empty_lbl.setText(gt("mem_card_empty"))

        self.tier_filter_cb.clear()
        self.tier_filter_cb.addItem(gt("members_tier_all"), "All")
        for raw_t in queries.VALID_TIERS:
            self.tier_filter_cb.addItem(gval(raw_t), raw_t)
        idx_t = self.tier_filter_cb.findData(prev_tier)
        if idx_t >= 0:
            self.tier_filter_cb.setCurrentIndex(idx_t)

        self.status_filter_cb.clear()
        self.status_filter_cb.addItem(gt("members_status_all"), "All")
        for raw_s in queries.VALID_STATUSES:
            self.status_filter_cb.addItem(gval(raw_s), raw_s)
        idx_s = self.status_filter_cb.findData(prev_st)
        if idx_s >= 0:
            self.status_filter_cb.setCurrentIndex(idx_s)

        self.table.setHorizontalHeaderLabels(
            [
                gt("col_id"),
                gt("col_name"),
                gt("col_email"),
                gt("col_tier"),
                gt("col_joined"),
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
        self.tier_filter_cb.setCurrentIndex(0)
        self.status_filter_cb.setCurrentIndex(0)
        self._updating_filters = False
        self.refresh_data()

    def refresh_data(self) -> None:
        try:
            kw = self.search_in.text().strip()
            tier = self.tier_filter_cb.currentData() or "All"
            status = self.status_filter_cb.currentData() or "All"

            rows = queries.search_members(keyword=kw, tier=tier, status=status)
            self._rows_cache = {int(r["member_id"]): r for r in rows}
            self.count_lbl.setText(gt("records_count", cnt=len(rows)))

            self.table.setSortingEnabled(False)
            self.table.setRowCount(len(rows))
            for idx, r in enumerate(rows):
                mid = int(r["member_id"])
                self.table.setItem(
                    idx,
                    0,
                    make_item(f"#{mid}", Qt.AlignmentFlag.AlignCenter, bold=True, user_data=mid),
                )
                self.table.setItem(idx, 1, make_item(r["full_name"], bold=True, serif=True))
                self.table.setItem(idx, 2, make_item(r["email"]))
                self.table.setItem(
                    idx,
                    3,
                    make_item(gval(r["membership_tier"]), Qt.AlignmentFlag.AlignCenter),
                )
                self.table.setItem(
                    idx,
                    4,
                    make_item(r["membership_date"], Qt.AlignmentFlag.AlignCenter),
                )
                self.table.setItem(idx, 5, make_status_item(r["status"]))
            self.table.setSortingEnabled(True)
            self.table.sortByColumn(0, Qt.SortOrder.AscendingOrder)

            if rows and self.table.currentRow() < 0:
                self.table.selectRow(0)
            self._update_preview_card()
        except (ValueError, DatabaseError) as err:
            show_error(self, gt("err_db_title"), str(err))

    def _current_member_row(self) -> dict | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if item is None:
            return None
        mid = int(item.data(Qt.ItemDataRole.UserRole))
        return self._rows_cache.get(mid) or queries.get_member_by_id(mid)

    def _selected_member_required(self) -> dict | None:
        member = self._current_member_row()
        if member is None:
            show_warning(self, gt("sel_required_t"), gt("sel_required_m"))
        return member

    def _update_preview_card(self) -> None:
        m = self._current_member_row()
        has_sel = m is not None
        self.p_formula_lbl.setVisible(has_sel)
        self.p_name_lbl.setVisible(has_sel)
        self.p_meta_box.setVisible(has_sel)
        self.p_empty_lbl.setVisible(not has_sel)

        if m is None:
            self.p_id_badge.setText("—")
            return

        mid_str = str(m["member_id"]).zfill(6)
        yy, t_digit, seq = mid_str[:2], mid_str[2], mid_str[3:]
        self.p_id_badge.setText(f"#{m['member_id']}")
        self.p_formula_lbl.setText(
            gt("mem_id_formula", yy=f"20{yy}", t=t_digit, tier=gval(m["membership_tier"]), seq=seq)
        )
        self.p_name_lbl.setText(m["full_name"])
        self.p_email_lbl.setText(f"{gt('col_email')}:  {m['email']}")
        self.p_phone_lbl.setText(f"{gt('col_phone')}:  {m['phone']}")
        self.p_tier_lbl.setText(f"{gt('col_tier')}:  {gval(m['membership_tier'])}")
        self.p_joined_lbl.setText(f"{gt('col_joined')}:  {m['membership_date']}")

        st_color = STATUS_FG_COLORS.get(m["status"], "#221E1C")
        self.p_status_lbl.setText(f"{gt('col_status')}:  ● {gval(m['status'])}")
        self.p_status_lbl.setStyleSheet(f"color: {st_color}; font-weight: 700;")

    def _on_add_member(self) -> None:
        dlg = MemberFormDialog(member=None, parent=self)
        if dlg.exec() and dlg.saved:
            self.global_refresh_cb()

    def _on_edit_member(self) -> None:
        m = self._selected_member_required()
        if m is None:
            return
        dlg = MemberFormDialog(member=m, parent=self)
        if dlg.exec() and dlg.saved:
            self.global_refresh_cb()

    def _on_toggle_status(self) -> None:
        m = self._selected_member_required()
        if m is None:
            return
        new_st = "Suspended" if m["status"] == "Active" else "Active"
        try:
            queries.update_member_status(int(m["member_id"]), new_st)
            self.global_refresh_cb()
        except (ValueError, DatabaseError) as err:
            show_error(self, gt("err_db_title"), str(err))

    def _on_delete_member(self) -> None:
        m = self._selected_member_required()
        if m is None:
            return
        if not ask_confirm(
            self,
            gt("mem_del_t"),
            gt(
                "mem_del_m",
                id=m["member_id"],
                name=m["full_name"],
                tier=gval(m["membership_tier"]),
                email=m["email"],
            ),
        ):
            return
        try:
            queries.delete_member(int(m["member_id"]))
            self.global_refresh_cb()
            show_info(
                self,
                gt("mem_updated_t"),
                gt("mem_deleted_m", id=m["member_id"], name=m["full_name"]),
            )
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))
