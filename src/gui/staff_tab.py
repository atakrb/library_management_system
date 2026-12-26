# Personel yönetimi, YYRNNN kimlik kartı ve CRUD işlemleri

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
    TableSelectionBar,
    add_menu_action,
    ask_confirm,
    attach_context_menu,
    btn_label,
    enable_checkbox_column,
    make_item,
    make_table,
    show_error,
    show_info,
    show_warning,
)


class StaffFormDialog(AnimatedDialog):
    # Personel atama (YYRNNN) ve profil/görev güncelleme (ON UPDATE CASCADE) formu

    def __init__(self, staff: dict | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.staff = staff
        self.saved = False
        self.setModal(True)
        self.setFixedWidth(480)
        self.setWindowTitle(
            gt("staff_dlg_edit", id=staff["staff_id"]) if staff else gt("staff_dlg_add")
        )
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        heading = QLabel(
            gt("staff_dlg_edit", id=self.staff["staff_id"])
            if self.staff
            else gt("staff_dlg_add")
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
        self.email_in.setPlaceholderText("name.surname@library.edu")

        self.role_cb = QComboBox()
        for raw_r in queries.VALID_STAFF_ROLES:
            self.role_cb.addItem(gval(raw_r), raw_r)

        form.addRow(self._lbl(gt("mem_f_fname") + " *"), self.fname_in)
        form.addRow(self._lbl(gt("mem_f_lname") + " *"), self.lname_in)
        form.addRow(self._lbl(gt("mem_f_email") + " *"), self.email_in)
        form.addRow(self._lbl(gt("staff_f_role") + " *"), self.role_cb)

        if self.staff is not None:
            self.fname_in.setText(self.staff["first_name"])
            self.lname_in.setText(self.staff["last_name"])
            self.email_in.setText(self.staff["email"])
            r_idx = self.role_cb.findData(self.staff["role"])
            if r_idx >= 0:
                self.role_cb.setCurrentIndex(r_idx)

            hint = QLabel(gt("staff_cascade_hint"))
            hint.setObjectName("MutedText")
            hint.setWordWrap(True)
            hint.setMinimumHeight(36)
            form.addRow("", hint)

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

    @staticmethod
    def _lbl(text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setObjectName("FieldLabel")
        return lbl

    def _on_save(self) -> None:
        role_val = str(self.role_cb.currentData())
        try:
            if self.staff is None:
                new_id = queries.add_staff(
                    first_name=self.fname_in.text(),
                    last_name=self.lname_in.text(),
                    email=self.email_in.text(),
                    role=role_val,
                )
                self.saved = True
                full_name = f"{self.fname_in.text().strip()} {self.lname_in.text().strip()}"
                show_info(
                    self,
                    gt("staff_added_t"),
                    gt("staff_added_m", name=full_name, role=gval(role_val), id=new_id),
                )
                self.accept()
            else:
                if not self.fname_in.text().strip() or not self.lname_in.text().strip():
                    raise ValueError("First name and last name cannot be empty.")
                updated = queries.update_staff(
                    staff_id=int(self.staff["staff_id"]),
                    first_name=self.fname_in.text(),
                    last_name=self.lname_in.text(),
                    email=self.email_in.text(),
                    role=role_val,
                )
                self.saved = True
                if updated:
                    if updated.get("id_changed"):
                        show_info(
                            self,
                            gt("staff_updated_t"),
                            gt(
                                "staff_cascade_m",
                                old_id=updated["old_staff_id"],
                                new_id=updated["staff_id"],
                            ),
                        )
                    else:
                        show_info(
                            self,
                            gt("staff_updated_t"),
                            gt(
                                "staff_updated_m",
                                id=updated["staff_id"],
                                name=updated["full_name"],
                                role=gval(updated["role"]),
                            ),
                        )
                self.accept()
        except ValueError as err:
            show_warning(self, gt("err_val_title"), str(err))
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))


class StaffTab(QWidget):
    # Yönetici (manager) personel rehberi, YYRNNN kimlik kartı ve tam CRUD ekranı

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

        self.btn_add = QPushButton()
        self.btn_add.setObjectName("PrimaryBtn")
        self.btn_add.setIcon(fa_icon("user-tie", "#FAF7F0", 13))
        self.btn_add.setIconSize(QSize(14, 14))
        self.btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add.clicked.connect(self._on_add_staff)

        self.btn_edit = QPushButton()
        self.btn_edit.setIcon(fa_icon("pen-to-square", "#5B4431", 13))
        self.btn_edit.setIconSize(QSize(14, 14))
        self.btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_edit.clicked.connect(self._on_edit_staff)

        self.btn_del = QPushButton()
        self.btn_del.setObjectName("DangerBtn")
        self.btn_del.setIcon(fa_icon("trash-can", "#FAF7F0", 13))
        self.btn_del.setIconSize(QSize(14, 14))
        self.btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_del.clicked.connect(self._on_delete_staff)

        for b in (self.btn_add, self.btn_edit, self.btn_del):
            header_row.addWidget(b)
        root.addLayout(header_row)

        # Parametreli Arama ve Görev Filtresi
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

        self.role_filter_cb = QComboBox()
        self.role_filter_cb.setMinimumWidth(205)
        self.role_filter_cb.currentIndexChanged.connect(self._on_filter_changed)

        self.btn_clear = QPushButton()
        self.btn_clear.setIcon(fa_icon("filter-circle-xmark", "#544B42", 13))
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.clicked.connect(self._on_clear_filters)

        self.count_lbl = QLabel("0")
        self.count_lbl.setObjectName("CountBadge")

        f_row.addWidget(self.search_in, 1)
        f_row.addWidget(self.role_filter_cb)
        f_row.addWidget(self.btn_clear)
        f_row.addWidget(self.count_lbl)
        root.addWidget(filter_card)

        # Ana Gövde: QSplitter ile Tablo + Sağ YYRNNN Kimlik Kartı
        splitter = QSplitter(Qt.Orientation.Horizontal)

        table_card = QFrame()
        table_card.setObjectName("Card")
        t_lay = QVBoxLayout(table_card)
        t_lay.setContentsMargins(12, 12, 12, 12)
        t_lay.setSpacing(8)
        self.table = make_table(6, stretch_cols=(2, 3))
        enable_checkbox_column(self.table)
        self.table.cellDoubleClicked.connect(self._on_row_double_clicked)
        attach_context_menu(self.table, self._build_context_menu)

        self.sel_bar = TableSelectionBar(self.table)
        self.sel_bar.selectionChanged.connect(lambda _ids: self._update_preview_card())
        self.sel_bar.add_bulk_action(
            "sel_bulk_del", "trash-can", self._on_bulk_delete_staff, "DangerBtn", "#FFFFFF"
        )
        t_lay.addWidget(self.sel_bar)
        t_lay.addWidget(self.table, 1)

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
        self.p_id_badge.setStyleSheet("color: #5B4431;")

        self.p_formula_lbl = QLabel("")
        self.p_formula_lbl.setStyleSheet(
            "background-color: #F5EFE6; color: #5B4431; border: 1px solid #E4D7C5; "
            "border-radius: 8px; padding: 6px 9px; font-size: 11px; font-weight: 600;"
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
        self.p_role_lbl = QLabel("")
        self.p_role_lbl.setWordWrap(True)
        self.p_hire_lbl = QLabel("")
        for w in (self.p_email_lbl, self.p_role_lbl, self.p_hire_lbl):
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
        add_menu_action(menu, gt("staff_btn_edit"), fa_icon("pen-to-square", "#5B4431", 13), self._on_edit_staff)
        menu.addSeparator()
        add_menu_action(menu, gt("staff_btn_del"), fa_icon("trash-can", "#B34B3E", 13), self._on_delete_staff)

    def retranslate_ui(self) -> None:
        self._updating_filters = True
        prev_r = self.role_filter_cb.currentData() or "All"

        self.heading_lbl.setText(gt("staff_heading"))
        self.sub_lbl.setText(gt("staff_sub"))
        self.btn_add.setText(btn_label(gt("staff_btn_add")))
        self.btn_edit.setText(btn_label(gt("staff_btn_edit")))
        self.btn_del.setText(btn_label(gt("staff_btn_del")))
        self.search_in.setPlaceholderText(gt("staff_search_ph"))
        self.btn_clear.setText(btn_label(gt("btn_clear_filters")))
        self.card_title_lbl.setText(gt("staff_card_heading"))
        self.p_empty_lbl.setText(gt("staff_card_empty"))

        self.role_filter_cb.clear()
        self.role_filter_cb.addItem(gt("staff_role_all"), "All")
        for raw_r in queries.VALID_STAFF_ROLES:
            self.role_filter_cb.addItem(gval(raw_r), raw_r)
        idx = self.role_filter_cb.findData(prev_r)
        if idx >= 0:
            self.role_filter_cb.setCurrentIndex(idx)

        self.table.setHorizontalHeaderLabels(
            [
                "",
                gt("col_id"),
                gt("col_name"),
                gt("col_email"),
                gt("col_role"),
                gt("col_hire"),
            ]
        )
        self.sel_bar.retranslate_ui()
        self._updating_filters = False
        self.refresh_data()

    def _on_filter_changed(self) -> None:
        if not self._updating_filters:
            self.refresh_data()

    def _on_clear_filters(self) -> None:
        self._updating_filters = True
        self.search_in.clear()
        self.role_filter_cb.setCurrentIndex(0)
        self._updating_filters = False
        self.refresh_data()

    def refresh_data(self) -> None:
        try:
            kw = self.search_in.text().strip()
            role = self.role_filter_cb.currentData() or "All"
            rows = queries.search_staff(keyword=kw, role=role)
            self._rows_cache = {int(r["staff_id"]): r for r in rows}
            self.count_lbl.setText(gt("records_count", cnt=len(rows)))

            self.table.setSortingEnabled(False)
            self.table.setRowCount(len(rows))
            self.sel_bar.clear_rows()
            for idx, r in enumerate(rows):
                sid = int(r["staff_id"])
                self.sel_bar.attach_row_checkbox(idx, sid)
                self.table.setItem(
                    idx,
                    1,
                    make_item(f"#{sid}", Qt.AlignmentFlag.AlignCenter, bold=True, user_data=sid),
                )
                self.table.setItem(idx, 2, make_item(r["full_name"], bold=True, serif=True))
                self.table.setItem(idx, 3, make_item(r["email"]))
                self.table.setItem(
                    idx,
                    4,
                    make_item(
                        gval(r["role"]),
                        Qt.AlignmentFlag.AlignCenter,
                        bold=True,
                        color_hex="#5B4431",
                    ),
                )
                self.table.setItem(
                    idx,
                    5,
                    make_item(r["hire_date"], Qt.AlignmentFlag.AlignCenter),
                )
            self.table.setSortingEnabled(True)
            self.table.sortByColumn(1, Qt.SortOrder.AscendingOrder)
            self._update_preview_card()
        except (ValueError, DatabaseError) as err:
            show_error(self, gt("err_db_title"), str(err))

    def _on_row_double_clicked(self, row: int, _col: int) -> None:
        self.sel_bar.select_only_row(row)
        self._on_edit_staff()

    def _active_staff_row(self) -> dict | None:
        sid = self.sel_bar.active_id()
        if sid is None:
            return None
        return self._rows_cache.get(sid) or queries.get_staff_by_id(sid)

    def _on_bulk_delete_staff(self, ids: list[int]) -> None:
        if not ids:
            return
        if not ask_confirm(self, gt("staff_del_t"), f"{gt('sel_bulk_del')} ({len(ids)})?"):
            return
        ok, fail = 0, 0
        for sid in ids:
            try:
                queries.delete_staff(sid)
                ok += 1
            except DatabaseError:
                fail += 1
        self.global_refresh_cb()
        msg = gt("sel_bulk_partial_m", ok=ok, fail=fail) if fail else gt("sel_bulk_done_m", ok=ok)
        show_info(self, gt("sel_bulk_done_t"), msg)

    def _update_preview_card(self) -> None:
        s = self._active_staff_row()
        has_sel = s is not None
        self.p_formula_lbl.setVisible(has_sel)
        self.p_name_lbl.setVisible(has_sel)
        self.p_meta_box.setVisible(has_sel)
        self.p_empty_lbl.setVisible(not has_sel)

        if s is None:
            self.p_id_badge.setText("—")
            return

        sid_str = str(s["staff_id"]).zfill(6)
        yy, r_digit, seq = sid_str[:2], sid_str[2], sid_str[3:]
        self.p_id_badge.setText(f"#{s['staff_id']}")
        self.p_formula_lbl.setText(
            gt("staff_id_formula", yy=f"20{yy}", r=r_digit, role=gval(s["role"]), seq=seq)
        )
        self.p_name_lbl.setText(s["full_name"])
        self.p_email_lbl.setText(f"{gt('col_email')}:  {s['email']}")
        self.p_role_lbl.setText(f"{gt('col_role')}:  {gval(s['role'])}")
        self.p_hire_lbl.setText(f"{gt('col_hire')}:  {s['hire_date']}")

    def _on_add_staff(self) -> None:
        dlg = StaffFormDialog(staff=None, parent=self)
        if dlg.exec() and dlg.saved:
            self.global_refresh_cb()

    def _on_edit_staff(self) -> None:
        sid = self.sel_bar.require_single_id(self)
        if sid is None:
            return
        s = self._rows_cache.get(sid) or queries.get_staff_by_id(sid)
        if s is None:
            return
        dlg = StaffFormDialog(staff=s, parent=self)
        if dlg.exec() and dlg.saved:
            self.global_refresh_cb()

    def _on_delete_staff(self) -> None:
        ids = self.sel_bar.require_ids(self)
        if not ids:
            return
        if len(ids) > 1:
            self._on_bulk_delete_staff(ids)
            return
        sid = ids[0]
        s = self._rows_cache.get(sid) or queries.get_staff_by_id(sid)
        if s is None:
            return
        if not ask_confirm(
            self,
            gt("staff_del_t"),
            gt(
                "staff_del_m",
                id=s["staff_id"],
                name=s["full_name"],
                role=gval(s["role"]),
            ),
        ):
            return
        try:
            queries.delete_staff(int(s["staff_id"]))
            self.global_refresh_cb()
            show_info(
                self,
                gt("staff_updated_t"),
                gt("staff_deleted_m", id=s["staff_id"], name=s["full_name"]),
            )
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))
