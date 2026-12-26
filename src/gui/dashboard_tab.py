# Genel bakış ekranı: özet KPI kartları, hızlı işlemler ve aktif kuyruk tabloları

from typing import Callable

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src import queries
from src.database import DatabaseError
from src.gui.i18n import gt
from src.gui.icons import fa_icon, fa_pixmap, serif_font
from src.gui.theme import (
    KpiCard,
    btn_label,
    make_item,
    make_status_item,
    make_table,
    show_error,
    show_info,
)


class DashboardTab(QWidget):
    # Ödünç masası (Circulation Desk) genel bakış ekranı

    def __init__(
        self,
        navigate_cb: Callable[[str], None],
        global_refresh_cb: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.navigate_cb = navigate_cb
        self.global_refresh_cb = global_refresh_cb
        self._build_ui()
        self.retranslate_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(15)

        # Üst Karşılama & Senkronizasyon Çubuğu
        header_row = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.welcome_lbl = QLabel()
        self.welcome_lbl.setFont(serif_font(20, QFont.Weight.Bold))
        self.sub_lbl = QLabel()
        self.sub_lbl.setObjectName("MutedText")
        title_col.addWidget(self.welcome_lbl)
        title_col.addWidget(self.sub_lbl)

        header_row.addLayout(title_col)
        header_row.addStretch()

        self.btn_sync = QPushButton()
        self.btn_sync.setObjectName("WarnBtn")
        self.btn_sync.setIcon(fa_icon("bolt", "#FAF7F0", 13))
        self.btn_sync.setIconSize(QSize(14, 14))
        self.btn_sync.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_sync.clicked.connect(self._on_auto_sync)

        self.btn_refresh = QPushButton()
        self.btn_refresh.setIcon(fa_icon("arrows-rotate", "#3D3630", 13))
        self.btn_refresh.setIconSize(QSize(14, 14))
        self.btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh.clicked.connect(self.refresh_data)

        header_row.addWidget(self.btn_sync)
        header_row.addWidget(self.btn_refresh)
        root.addLayout(header_row)

        # Özet KPI Kartları
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)

        self.card_catalog = KpiCard("book-open", accent_hex="#5B4431", badge_bg="#F5EFE6")
        self.card_members = KpiCard("users", accent_hex="#447454", badge_bg="#EEF4F0")
        self.card_loans = KpiCard("right-left", accent_hex="#B08247", badge_bg="#F8F1E4")
        self.card_fines = KpiCard("coins", accent_hex="#B34B3E", badge_bg="#F9ECEA")

        kpi_row.addWidget(self.card_catalog, 1)
        kpi_row.addWidget(self.card_members, 1)
        kpi_row.addWidget(self.card_loans, 1)
        kpi_row.addWidget(self.card_fines, 1)
        root.addLayout(kpi_row)

        # Hızlı Masa İşlemleri Kısayol Çubuğu
        qa_row = QHBoxLayout()
        qa_row.setSpacing(10)

        self.btn_qa_checkout = QPushButton()
        self.btn_qa_checkout.setObjectName("PrimaryBtn")
        self.btn_qa_checkout.setIcon(fa_icon("hand-holding", "#FAF7F0", 13))
        self.btn_qa_checkout.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_qa_checkout.clicked.connect(lambda: self.navigate_cb("loans"))

        self.btn_qa_return = QPushButton()
        self.btn_qa_return.setObjectName("SuccessBtn")
        self.btn_qa_return.setIcon(fa_icon("rotate-left", "#FAF7F0", 13))
        self.btn_qa_return.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_qa_return.clicked.connect(lambda: self.navigate_cb("loans"))

        self.btn_qa_member = QPushButton()
        self.btn_qa_member.setIcon(fa_icon("user-plus", "#5B4431", 13))
        self.btn_qa_member.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_qa_member.clicked.connect(lambda: self.navigate_cb("members"))

        self.btn_qa_book = QPushButton()
        self.btn_qa_book.setIcon(fa_icon("plus", "#5B4431", 13))
        self.btn_qa_book.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_qa_book.clicked.connect(lambda: self.navigate_cb("books"))

        for b in (
            self.btn_qa_checkout,
            self.btn_qa_return,
            self.btn_qa_member,
            self.btn_qa_book,
        ):
            b.setIconSize(QSize(14, 14))
            qa_row.addWidget(b)

        qa_row.addStretch()
        root.addLayout(qa_row)

        # İki Canlı INNER JOIN Operasyon Tablosu
        tables_row = QHBoxLayout()
        tables_row.setSpacing(14)

        ovd_card = QFrame()
        ovd_card.setObjectName("Card")
        ovd_layout = QVBoxLayout(ovd_card)
        ovd_layout.setContentsMargins(14, 12, 14, 14)
        ovd_layout.setSpacing(8)

        ovd_hdr = QHBoxLayout()
        ovd_ic = QLabel()
        ovd_ic.setPixmap(fa_pixmap("triangle-exclamation", color="#B34B3E", size=15))
        self.ovd_title_lbl = QLabel()
        self.ovd_title_lbl.setObjectName("SectionTitle")
        ovd_hdr.addWidget(ovd_ic)
        ovd_hdr.addWidget(self.ovd_title_lbl)
        ovd_hdr.addStretch()

        self.ovd_table = make_table(5, stretch_cols=(1, 2))
        ovd_layout.addLayout(ovd_hdr)
        ovd_layout.addWidget(self.ovd_table, 1)

        res_card = QFrame()
        res_card.setObjectName("Card")
        res_layout = QVBoxLayout(res_card)
        res_layout.setContentsMargins(14, 12, 14, 14)
        res_layout.setSpacing(8)

        res_hdr = QHBoxLayout()
        res_ic = QLabel()
        res_ic.setPixmap(fa_pixmap("bookmark", color="#B08247", size=15))
        self.res_title_lbl = QLabel()
        self.res_title_lbl.setObjectName("SectionTitle")
        res_hdr.addWidget(res_ic)
        res_hdr.addWidget(self.res_title_lbl)
        res_hdr.addStretch()

        self.res_table = make_table(5, stretch_cols=(1, 2))
        res_layout.addLayout(res_hdr)
        res_layout.addWidget(self.res_table, 1)

        tables_row.addWidget(ovd_card, 1)
        tables_row.addWidget(res_card, 1)
        root.addLayout(tables_row, 1)

    def retranslate_ui(self) -> None:
        self.welcome_lbl.setText(gt("dash_welcome_admin"))
        self.sub_lbl.setText(gt("dash_sub"))
        self.btn_sync.setText(btn_label(gt("qa_autosync")))
        self.btn_refresh.setText(btn_label(gt("btn_refresh")))

        self.btn_qa_checkout.setText(gt("qa_checkout"))
        self.btn_qa_return.setText(gt("qa_return"))
        self.btn_qa_member.setText(gt("qa_add_member"))
        self.btn_qa_book.setText(gt("qa_add_book"))

        self.ovd_title_lbl.setText(gt("dash_ovd_title"))
        self.ovd_table.setHorizontalHeaderLabels(
            [
                gt("col_loan_id"),
                gt("col_title"),
                gt("col_member"),
                gt("col_due_date"),
                gt("col_status"),
            ]
        )

        self.res_title_lbl.setText(gt("dash_res_title"))
        self.res_table.setHorizontalHeaderLabels(
            [
                gt("col_res_id"),
                gt("col_title"),
                gt("col_member"),
                gt("col_exp_date"),
                gt("col_status"),
            ]
        )
        self.refresh_data()

    def refresh_data(self) -> None:
        try:
            stats = queries.get_dashboard_stats()
            self.card_catalog.set_content(
                gt("kpi_catalog_t"),
                float(stats["total_titles"]),
                gt("kpi_catalog_s", avail=stats["available_copies"], total=stats["total_copies"]),
            )
            self.card_members.set_content(
                gt("kpi_members_t"),
                float(stats["active_members"]),
                gt("kpi_members_s"),
            )
            self.card_loans.set_content(
                gt("kpi_loans_t"),
                float(stats["active_loans"]),
                gt("kpi_loans_s", ovd=stats["overdue_loans"]),
            )
            self.card_fines.set_content(
                gt("kpi_fines_t"),
                float(stats["unpaid_fines"]),
                gt("kpi_fines_s"),
                is_currency=True,
            )

            self._populate_overdue_table()
            self._populate_reservations_table()
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))

    def _populate_overdue_table(self) -> None:
        rows = queries.search_loans(status="Overdue")
        self.ovd_table.setSortingEnabled(False)
        self.ovd_table.setRowCount(len(rows))
        for idx, r in enumerate(rows):
            self.ovd_table.setItem(
                idx,
                0,
                make_item(
                    f"#{r['loan_id']}",
                    Qt.AlignmentFlag.AlignCenter,
                    bold=True,
                    user_data=int(r["loan_id"]),
                ),
            )
            self.ovd_table.setItem(idx, 1, make_item(r["book_title"], bold=True, serif=True))
            self.ovd_table.setItem(idx, 2, make_item(r["member_name"]))
            self.ovd_table.setItem(
                idx,
                3,
                make_item(
                    r["due_date"],
                    Qt.AlignmentFlag.AlignCenter,
                    bold=True,
                    color_hex="#B34B3E",
                ),
            )
            self.ovd_table.setItem(idx, 4, make_status_item(r["status"]))
        self.ovd_table.setSortingEnabled(True)
        self.ovd_table.sortByColumn(0, Qt.SortOrder.AscendingOrder)

    def _populate_reservations_table(self) -> None:
        rows = queries.search_reservations(status="Active")
        self.res_table.setSortingEnabled(False)
        self.res_table.setRowCount(len(rows))
        for idx, r in enumerate(rows):
            self.res_table.setItem(
                idx,
                0,
                make_item(
                    f"#{r['reservation_id']}",
                    Qt.AlignmentFlag.AlignCenter,
                    bold=True,
                    user_data=int(r["reservation_id"]),
                ),
            )
            self.res_table.setItem(idx, 1, make_item(r["book_title"], bold=True, serif=True))
            self.res_table.setItem(idx, 2, make_item(r["member_name"]))
            self.res_table.setItem(
                idx,
                3,
                make_item(r["expiry_date"], Qt.AlignmentFlag.AlignCenter),
            )
            self.res_table.setItem(idx, 4, make_status_item(r["status"]))
        self.res_table.setSortingEnabled(True)
        self.res_table.sortByColumn(0, Qt.SortOrder.AscendingOrder)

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
