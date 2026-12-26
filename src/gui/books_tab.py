# Kitap Kataloğu (books + authors + categories) tam CRUD, hızlı yazar/kategori ekleme ve UTF-8 filtreleme sekmesi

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
    QSpinBox,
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
    enable_checkbox_column,
    make_item,
    make_table,
    show_error,
    show_info,
    show_warning,
)


class AuthorDialog(AnimatedDialog):
    # Yeni yazar ekleme modal penceresi (INSERT INTO authors)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.created_author_id: int | None = None
        self.setModal(True)
        self.setFixedWidth(410)
        self.setWindowTitle(gt("author_dlg_t"))

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(14)

        heading = QLabel(gt("author_dlg_t"))
        heading.setFont(serif_font(18, QFont.Weight.Bold))
        root.addWidget(heading)

        card = QFrame()
        card.setObjectName("Card")
        form = QFormLayout(card)
        form.setContentsMargins(18, 16, 18, 16)
        form.setSpacing(10)

        self.fname_in = QLineEdit()
        self.lname_in = QLineEdit()
        self.nat_in = QLineEdit()
        self.birth_in = QLineEdit()
        self.birth_in.setPlaceholderText("e.g. 1952")

        form.addRow(self._lbl(gt("mem_f_fname") + " *"), self.fname_in)
        form.addRow(self._lbl(gt("mem_f_lname") + " *"), self.lname_in)
        form.addRow(self._lbl(gt("author_f_nat")), self.nat_in)
        form.addRow(self._lbl(gt("author_f_birth")), self.birth_in)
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
        try:
            new_id = queries.add_author(
                first_name=self.fname_in.text(),
                last_name=self.lname_in.text(),
                nationality=self.nat_in.text(),
                birth_year=self.birth_in.text(),
            )
            self.created_author_id = new_id
            full_name = f"{self.fname_in.text().strip()} {self.lname_in.text().strip()}"
            show_info(self, gt("book_saved_t"), gt("author_added_m", name=full_name, id=new_id))
            self.accept()
        except ValueError as err:
            show_warning(self, gt("err_val_title"), str(err))
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))


class CategoryDialog(AnimatedDialog):
    # Yeni kategori ekleme modal penceresi (INSERT INTO categories)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.created_category_id: int | None = None
        self.setModal(True)
        self.setFixedWidth(410)
        self.setWindowTitle(gt("cat_dlg_t"))

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(14)

        heading = QLabel(gt("cat_dlg_t"))
        heading.setFont(serif_font(18, QFont.Weight.Bold))
        root.addWidget(heading)

        card = QFrame()
        card.setObjectName("Card")
        form = QFormLayout(card)
        form.setContentsMargins(18, 16, 18, 16)
        form.setSpacing(10)

        self.name_in = QLineEdit()
        self.desc_in = QLineEdit()

        form.addRow(self._lbl(gt("cat_f_name") + " *"), self.name_in)
        form.addRow(self._lbl(gt("cat_f_desc")), self.desc_in)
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
        try:
            new_id = queries.add_category(
                category_name=self.name_in.text(),
                description=self.desc_in.text(),
            )
            self.created_category_id = new_id
            show_info(
                self,
                gt("book_saved_t"),
                gt("cat_added_m", name=self.name_in.text().strip(), id=new_id),
            )
            self.accept()
        except ValueError as err:
            show_warning(self, gt("err_val_title"), str(err))
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))


class BookFormDialog(AnimatedDialog):
    # Kitap ekleme ve düzenleme modal formu (INSERT / UPDATE books)

    def __init__(self, book: dict | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.book = book
        self.saved = False
        self.setModal(True)
        self.setFixedWidth(510)
        self.setWindowTitle(
            gt("book_dlg_edit", id=book["book_id"]) if book else gt("book_dlg_add")
        )
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        heading = QLabel(
            gt("book_dlg_edit", id=self.book["book_id"]) if self.book else gt("book_dlg_add")
        )
        heading.setFont(serif_font(19, QFont.Weight.Bold))
        root.addWidget(heading)

        card = QFrame()
        card.setObjectName("Card")
        form = QFormLayout(card)
        form.setContentsMargins(18, 16, 18, 16)
        form.setSpacing(11)

        self.isbn_in = QLineEdit()
        self.isbn_in.setPlaceholderText("978-...")
        self.title_in = QLineEdit()

        # Yazar açılır listesi + hızlı ekle butonu
        author_row = QHBoxLayout()
        author_row.setSpacing(6)
        self.author_cb = QComboBox()
        btn_new_author = QPushButton()
        btn_new_author.setAutoDefault(False)
        btn_new_author.setIcon(fa_icon("plus", "#5B4431", 12))
        btn_new_author.setToolTip(gt("books_btn_author"))
        btn_new_author.setFixedWidth(36)
        btn_new_author.clicked.connect(self._on_quick_author)
        author_row.addWidget(self.author_cb, 1)
        author_row.addWidget(btn_new_author)

        # Kategori açılır listesi + hızlı ekle butonu
        cat_row = QHBoxLayout()
        cat_row.setSpacing(6)
        self.cat_cb = QComboBox()
        btn_new_cat = QPushButton()
        btn_new_cat.setAutoDefault(False)
        btn_new_cat.setIcon(fa_icon("plus", "#5B4431", 12))
        btn_new_cat.setToolTip(gt("books_btn_category"))
        btn_new_cat.setFixedWidth(36)
        btn_new_cat.clicked.connect(self._on_quick_category)
        cat_row.addWidget(self.cat_cb, 1)
        cat_row.addWidget(btn_new_cat)

        self.pub_in = QLineEdit("Academic Press")
        self.year_in = QLineEdit()
        self.year_in.setPlaceholderText("1450 – 2100")
        self.shelf_in = QLineEdit("CS-A1")

        self.copies_spin = QSpinBox()
        self.copies_spin.setRange(1, 500)
        self.copies_spin.setValue(1)

        self._reload_authors()
        self._reload_categories()

        form.addRow(self._lbl(gt("book_f_isbn") + " *"), self.isbn_in)
        form.addRow(self._lbl(gt("book_f_title") + " *"), self.title_in)
        form.addRow(self._lbl(gt("book_f_author") + " *"), author_row)
        form.addRow(self._lbl(gt("book_f_category") + " *"), cat_row)
        form.addRow(self._lbl(gt("book_f_publisher")), self.pub_in)
        form.addRow(self._lbl(gt("book_f_year")), self.year_in)
        form.addRow(self._lbl(gt("book_f_shelf")), self.shelf_in)
        form.addRow(self._lbl(gt("book_f_copies") + " *"), self.copies_spin)

        if self.book:
            self.isbn_in.setText(self.book["isbn"])
            self.title_in.setText(self.book["title"])
            self._select_combo_data(self.author_cb, self.book["author_id"])
            self._select_combo_data(self.cat_cb, self.book["category_id"])
            self.pub_in.setText(self.book["publisher"] or "")
            self.year_in.setText(
                str(self.book["publication_year"]) if self.book["publication_year"] else ""
            )
            self.shelf_in.setText(self.book["shelf_location"] or "")
            borrowed = int(self.book["total_copies"]) - int(self.book["available_copies"])
            min_copies = max(1, borrowed)
            self.copies_spin.setMinimum(min_copies)
            self.copies_spin.setValue(int(self.book["total_copies"]))

            note = QLabel(gt("book_borrowed_note", cnt=borrowed, min_c=min_copies))
            note.setObjectName("MutedText")
            note.setWordWrap(True)
            form.addRow("", note)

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

    @staticmethod
    def _select_combo_data(combo: QComboBox, target_id: int) -> None:
        idx = combo.findData(int(target_id))
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def _reload_authors(self, select_id: int | None = None) -> None:
        self.author_cb.clear()
        for a in queries.list_authors():
            self.author_cb.addItem(f"{a['full_name']} ({a['nationality']})", int(a["author_id"]))
        if select_id is not None:
            self._select_combo_data(self.author_cb, select_id)

    def _reload_categories(self, select_id: int | None = None) -> None:
        self.cat_cb.clear()
        for c in queries.list_categories():
            self.cat_cb.addItem(c["category_name"], int(c["category_id"]))
        if select_id is not None:
            self._select_combo_data(self.cat_cb, select_id)

    def _on_quick_author(self) -> None:
        dlg = AuthorDialog(self)
        if dlg.exec() and dlg.created_author_id is not None:
            self._reload_authors(select_id=dlg.created_author_id)

    def _on_quick_category(self) -> None:
        dlg = CategoryDialog(self)
        if dlg.exec() and dlg.created_category_id is not None:
            self._reload_categories(select_id=dlg.created_category_id)

    def _on_save(self) -> None:
        author_id = self.author_cb.currentData()
        cat_id = self.cat_cb.currentData()
        try:
            if self.book is None:
                new_id = queries.add_book(
                    isbn=self.isbn_in.text(),
                    title=self.title_in.text(),
                    author_id=int(author_id),
                    category_id=int(cat_id),
                    publisher=self.pub_in.text(),
                    publication_year=self.year_in.text(),
                    shelf_location=self.shelf_in.text(),
                    total_copies=self.copies_spin.value(),
                )
                self.saved = True
                show_info(
                    self,
                    gt("book_saved_t"),
                    gt("book_added_m", title=self.title_in.text().strip(), id=new_id),
                )
                self.accept()
            else:
                updated = queries.update_book(
                    book_id=int(self.book["book_id"]),
                    isbn=self.isbn_in.text(),
                    title=self.title_in.text(),
                    author_id=int(author_id),
                    category_id=int(cat_id),
                    publisher=self.pub_in.text(),
                    publication_year=self.year_in.text(),
                    shelf_location=self.shelf_in.text(),
                    total_copies=self.copies_spin.value(),
                )
                self.saved = True
                if updated:
                    show_info(
                        self,
                        gt("book_saved_t"),
                        gt(
                            "book_updated_m",
                            id=updated["book_id"],
                            title=updated["title"],
                            stock=updated["stock"],
                        ),
                    )
                self.accept()
        except ValueError as err:
            show_warning(self, gt("err_val_title"), str(err))
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))


class BooksTab(QWidget):
    # 3 tablolu INNER JOIN kitap kataloğu, UTF-8 parametreli filtreleme ve tam CRUD ekranı

    def __init__(
        self,
        global_refresh_cb: Callable[[], None],
        can_delete: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.global_refresh_cb = global_refresh_cb
        self.can_delete = can_delete
        self._updating_filters = False
        self._rows_cache: dict[int, dict] = {}
        self._build_ui()
        self.retranslate_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(14)

        # Üst Başlık ve CRUD Aksiyon Çubuğu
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

        self.btn_author = QPushButton()
        self.btn_author.setIcon(fa_icon("feather-pointed", "#3D3630", 13))
        self.btn_author.setIconSize(QSize(14, 14))
        self.btn_author.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_author.clicked.connect(self._on_new_author)

        self.btn_category = QPushButton()
        self.btn_category.setIcon(fa_icon("tags", "#3D3630", 13))
        self.btn_category.setIconSize(QSize(14, 14))
        self.btn_category.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_category.clicked.connect(self._on_new_category)

        self.btn_add = QPushButton()
        self.btn_add.setObjectName("PrimaryBtn")
        self.btn_add.setIcon(fa_icon("plus", "#FAF7F0", 13))
        self.btn_add.setIconSize(QSize(14, 14))
        self.btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add.clicked.connect(self._on_add_book)

        self.btn_edit = QPushButton()
        self.btn_edit.setIcon(fa_icon("pen-to-square", "#5B4431", 13))
        self.btn_edit.setIconSize(QSize(14, 14))
        self.btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_edit.clicked.connect(self._on_edit_book)

        self.btn_del = QPushButton()
        self.btn_del.setObjectName("DangerBtn")
        self.btn_del.setIcon(fa_icon("trash-can", "#FAF7F0", 13))
        self.btn_del.setIconSize(QSize(14, 14))
        self.btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_del.clicked.connect(self._on_delete_book)

        for b in (self.btn_author, self.btn_category, self.btn_add, self.btn_edit, self.btn_del):
            header_row.addWidget(b)
        self.btn_del.setVisible(self.can_delete)

        root.addLayout(header_row)

        # Parametreli Arama ve Çoklu Filtre Kartı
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

        self.cat_filter_cb = QComboBox()
        self.cat_filter_cb.setMinimumWidth(185)
        self.cat_filter_cb.currentIndexChanged.connect(self._on_filter_changed)

        self.avail_filter_cb = QComboBox()
        self.avail_filter_cb.setMinimumWidth(150)
        self.avail_filter_cb.currentIndexChanged.connect(self._on_filter_changed)

        self.btn_clear = QPushButton()
        self.btn_clear.setIcon(fa_icon("filter-circle-xmark", "#544B42", 13))
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear.clicked.connect(self._on_clear_filters)

        self.count_lbl = QLabel("0")
        self.count_lbl.setObjectName("CountBadge")

        f_row.addWidget(self.search_in, 1)
        f_row.addWidget(self.cat_filter_cb)
        f_row.addWidget(self.avail_filter_cb)
        f_row.addWidget(self.btn_clear)
        f_row.addWidget(self.count_lbl)
        root.addWidget(filter_card)

        # Katalog Tablosu
        table_card = QFrame()
        table_card.setObjectName("Card")
        t_lay = QVBoxLayout(table_card)
        t_lay.setContentsMargins(12, 12, 12, 12)
        t_lay.setSpacing(8)

        self.table = make_table(10, stretch_cols=(3, 4))
        enable_checkbox_column(self.table)
        self.table.cellDoubleClicked.connect(self._on_row_double_clicked)
        attach_context_menu(self.table, self._build_context_menu)

        self.sel_bar = TableSelectionBar(self.table)
        if self.can_delete:
            self.sel_bar.add_bulk_action(
                "sel_bulk_del", "trash-can", self._on_bulk_delete_books, "DangerBtn", "#FFFFFF"
            )
        t_lay.addWidget(self.sel_bar)
        t_lay.addWidget(self.table, 1)
        root.addWidget(table_card, 1)

    def _build_context_menu(self, menu: QMenu) -> None:
        add_menu_action(menu, gt("books_btn_edit"), fa_icon("pen-to-square", "#5B4431", 13), self._on_edit_book)
        if self.can_delete:
            menu.addSeparator()
            add_menu_action(menu, gt("books_btn_del"), fa_icon("trash-can", "#B34B3E", 13), self._on_delete_book)

    def retranslate_ui(self) -> None:
        self._updating_filters = True
        prev_cat = self.cat_filter_cb.currentData()
        prev_avail = self.avail_filter_cb.currentData() or "All"

        self.heading_lbl.setText(gt("books_heading"))
        self.sub_lbl.setText(gt("books_sub"))
        self.btn_author.setText(gt("books_btn_author"))
        self.btn_category.setText(gt("books_btn_category"))
        self.btn_add.setText(gt("books_btn_add"))
        self.btn_edit.setText(gt("books_btn_edit"))
        self.btn_del.setText(gt("books_btn_del"))
        self.search_in.setPlaceholderText(gt("books_search_ph"))
        self.btn_clear.setText(gt("btn_clear_filters"))

        self._populate_category_filter(prev_cat)

        self.avail_filter_cb.clear()
        for raw in ("All", "Available", "Out of Stock"):
            self.avail_filter_cb.addItem(gval(raw), raw)
        idx_a = self.avail_filter_cb.findData(prev_avail)
        if idx_a >= 0:
            self.avail_filter_cb.setCurrentIndex(idx_a)

        self.table.setHorizontalHeaderLabels(
            [
                "",
                gt("col_id"),
                gt("col_isbn"),
                gt("col_title"),
                gt("col_author"),
                gt("col_category"),
                gt("col_publisher"),
                gt("col_year"),
                gt("col_shelf"),
                gt("col_stock"),
            ]
        )
        self.sel_bar.retranslate_ui()
        self._updating_filters = False
        self.refresh_data()

    def _populate_category_filter(self, select_id: int | None = None) -> None:
        self.cat_filter_cb.clear()
        self.cat_filter_cb.addItem(gt("books_cat_all"), None)
        for c in queries.list_categories():
            self.cat_filter_cb.addItem(c["category_name"], int(c["category_id"]))
        if select_id is not None:
            idx = self.cat_filter_cb.findData(select_id)
            if idx >= 0:
                self.cat_filter_cb.setCurrentIndex(idx)

    def _on_filter_changed(self) -> None:
        if not self._updating_filters:
            self.refresh_data()

    def _on_clear_filters(self) -> None:
        self._updating_filters = True
        self.search_in.clear()
        self.cat_filter_cb.setCurrentIndex(0)
        self.avail_filter_cb.setCurrentIndex(0)
        self._updating_filters = False
        self.refresh_data()

    def refresh_data(self) -> None:
        try:
            # Kategori listesini güncel tut
            if not self._updating_filters:
                self._updating_filters = True
                cur_cat = self.cat_filter_cb.currentData()
                self._populate_category_filter(cur_cat)
                self._updating_filters = False

            kw = self.search_in.text().strip()
            cat_id = self.cat_filter_cb.currentData()
            avail = self.avail_filter_cb.currentData() or "All"

            rows = queries.filter_books(keyword=kw, category_id=cat_id, availability=avail)
            self._rows_cache = {int(r["book_id"]): r for r in rows}
            self.count_lbl.setText(gt("records_count", cnt=len(rows)))

            self.table.setSortingEnabled(False)
            self.table.setRowCount(len(rows))
            self.sel_bar.clear_rows()
            for idx, r in enumerate(rows):
                bid = int(r["book_id"])
                self.sel_bar.attach_row_checkbox(idx, bid)
                self.table.setItem(
                    idx,
                    1,
                    make_item(str(bid), Qt.AlignmentFlag.AlignCenter, bold=True, user_data=bid),
                )
                self.table.setItem(idx, 2, make_item(r["isbn"]))
                self.table.setItem(idx, 3, make_item(r["title"], bold=True, serif=True))
                self.table.setItem(idx, 4, make_item(r["author_name"]))
                self.table.setItem(idx, 5, make_item(r["category_name"]))
                self.table.setItem(idx, 6, make_item(r["publisher"] or "-"))
                self.table.setItem(
                    idx,
                    7,
                    make_item(
                        str(r["publication_year"] or "-"),
                        Qt.AlignmentFlag.AlignCenter,
                    ),
                )
                self.table.setItem(
                    idx,
                    8,
                    make_item(r["shelf_location"] or "-", Qt.AlignmentFlag.AlignCenter),
                )

                avail_c = int(r["available_copies"])
                stock_txt = (
                    f"{r['stock']} ({gt('out_short')})" if avail_c == 0 else str(r["stock"])
                )
                stock_color = "#B34B3E" if avail_c == 0 else "#447454"
                self.table.setItem(
                    idx,
                    9,
                    make_item(
                        stock_txt,
                        Qt.AlignmentFlag.AlignCenter,
                        bold=True,
                        color_hex=stock_color,
                    ),
                )
            self.table.setSortingEnabled(True)
            self.table.sortByColumn(1, Qt.SortOrder.AscendingOrder)
        except (ValueError, DatabaseError) as err:
            show_error(self, gt("err_db_title"), str(err))

    def _on_row_double_clicked(self, row: int, _col: int) -> None:
        self.sel_bar.select_only_row(row)
        self._on_edit_book()

    def _selected_single_book(self) -> dict | None:
        bid = self.sel_bar.require_single_id(self)
        if bid is None:
            return None
        return self._rows_cache.get(bid) or queries.get_book_by_id(bid)

    def _on_bulk_delete_books(self, ids: list[int]) -> None:
        if not ids:
            return
        if not ask_confirm(self, gt("book_del_t"), f"{gt('sel_bulk_del')} ({len(ids)})?"):
            return
        ok, fail = 0, 0
        for bid in ids:
            try:
                queries.delete_book(bid)
                ok += 1
            except DatabaseError:
                fail += 1
        self.global_refresh_cb()
        msg = gt("sel_bulk_partial_m", ok=ok, fail=fail) if fail else gt("sel_bulk_done_m", ok=ok)
        show_info(self, gt("sel_bulk_done_t"), msg)

    def _on_new_author(self) -> None:
        dlg = AuthorDialog(self)
        if dlg.exec():
            self.global_refresh_cb()

    def _on_new_category(self) -> None:
        dlg = CategoryDialog(self)
        if dlg.exec():
            self.global_refresh_cb()

    def _on_add_book(self) -> None:
        dlg = BookFormDialog(book=None, parent=self)
        if dlg.exec() and dlg.saved:
            self.global_refresh_cb()

    def _on_edit_book(self) -> None:
        book = self._selected_single_book()
        if book is None:
            return
        dlg = BookFormDialog(book=book, parent=self)
        if dlg.exec() and dlg.saved:
            self.global_refresh_cb()

    def _on_delete_book(self) -> None:
        ids = self.sel_bar.require_ids(self)
        if not ids:
            return
        if len(ids) > 1:
            self._on_bulk_delete_books(ids)
            return
        bid = ids[0]
        book = self._rows_cache.get(bid) or queries.get_book_by_id(bid)
        if book is None:
            return
        if not ask_confirm(
            self,
            gt("book_del_t"),
            gt(
                "book_del_m",
                id=book["book_id"],
                title=book["title"],
                isbn=book["isbn"],
                stock=book["stock"],
            ),
        ):
            return
        try:
            queries.delete_book(int(book["book_id"]))
            self.global_refresh_cb()
            show_info(
                self,
                gt("book_saved_t"),
                gt("book_deleted_m", id=book["book_id"], title=book["title"]),
            )
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))
