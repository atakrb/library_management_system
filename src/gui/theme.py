# Uygulama renk paleti, QSS stil tanımları ve ortak tablo/mesaj bileşenleri

from typing import Callable

from PySide6.QtCore import QPoint, Qt, QVariantAnimation
from PySide6.QtGui import QAction, QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.gui.animations import animate_number
from src.gui.i18n import gval
from src.gui.icons import fa_pixmap, sans_font, serif_font

APP_STYLESHEET = """
QMainWindow, QDialog {
    background-color: #F4EFE6;
    color: #221E1C;
    font-family: "Plus Jakarta Sans", "Segoe UI", sans-serif;
    font-size: 13px;
}

QWidget {
    color: #221E1C;
    font-family: "Plus Jakarta Sans", "Segoe UI", sans-serif;
    font-size: 13px;
}

/* Sol Menü */
QFrame#Sidebar {
    background-color: #1C1815;
    border-right: 1px solid #2E2722;
}

QLabel#BrandTitle {
    color: #F5EFE4;
    font-family: "Lora", Georgia, serif;
    font-size: 19px;
    font-weight: 700;
    letter-spacing: 0.4px;
}

QLabel#BrandSub {
    color: #A3988B;
    font-size: 11px;
}

QLabel#NavSection {
    color: #857B70;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.3px;
    padding-left: 12px;
    padding-top: 10px;
}

QPushButton[nav="true"] {
    background-color: transparent;
    color: #CFC6B9;
    text-align: left;
    padding: 10px 14px 10px 16px;
    border-radius: 7px;
    border: 1px solid transparent;
    font-size: 13px;
    font-weight: 600;
}

QPushButton[nav="true"]:hover {
    background-color: #2A2420;
    color: #FAF6EE;
}

QPushButton[nav="true"]:checked {
    background-color: #24382D;
    color: #FAF6EE;
    border: 1px solid #385746;
}

QPushButton[nav="true"][collapsed="true"] {
    text-align: center;
    padding: 10px 0px;
}

QPushButton#SidebarToggleBtn {
    background-color: #26201C;
    color: #DFD7CB;
    border: 1px solid #3A322C;
    border-radius: 7px;
    padding: 0px;
}

QPushButton#SidebarToggleBtn:hover {
    background-color: #332B25;
    border-color: #C89B53;
}

QPushButton#SidebarUtilBtn {
    background-color: #26201C;
    color: #DFD7CB;
    border: 1px solid #3A322C;
    border-radius: 7px;
    padding: 8px 12px;
    text-align: left;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#SidebarUtilBtn[collapsed="true"] {
    text-align: center;
    padding: 8px 0px;
}

QPushButton#SidebarUtilBtn:hover {
    background-color: #332B25;
    color: #FFFFFF;
    border-color: #C89B53;
}

/* Üst Başlık Çubuğu */
QFrame#TopBar {
    background-color: #FCF9F4;
    border-bottom: 1px solid #DED6C8;
}

QLabel#PageTitle {
    color: #1F1B18;
    font-family: "Lora", Georgia, serif;
    font-size: 21px;
    font-weight: 700;
}

QLabel#RoleBadgeAdmin {
    background-color: #E8EFEA;
    color: #214234;
    border: 1px solid #B8CBBF;
    border-radius: 11px;
    padding: 4px 12px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#RoleBadgeManager {
    background-color: #F6ECDA;
    color: #875A19;
    border: 1px solid #DEC292;
    border-radius: 11px;
    padding: 4px 12px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#DbBadge {
    background-color: #EFECE4;
    color: #4A433C;
    border: 1px solid #D5CCB9;
    border-radius: 11px;
    padding: 4px 12px;
    font-size: 11px;
    font-weight: 600;
}

QLabel#CountBadge {
    background-color: #EDE7DC;
    color: #544B42;
    border: 1px solid #D8CFC0;
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
}

/* Kartlar ve Paneller */
QFrame#Card {
    background-color: #FCF9F4;
    border: 1px solid #DED6C8;
    border-radius: 10px;
}

QFrame#SubCard {
    background-color: #F7F3EA;
    border: 1px solid #E2D9C8;
    border-radius: 8px;
}

QFrame#KpiCard {
    background-color: #FCF9F4;
    border: 1px solid #DED6C8;
    border-radius: 10px;
}

QLabel#KpiTitle {
    color: #746A5E;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.6px;
}

QLabel#KpiSub {
    color: #6E655B;
    font-size: 11px;
}

QLabel#SectionTitle {
    color: #1F1B18;
    font-family: "Lora", Georgia, serif;
    font-size: 15px;
    font-weight: 700;
}

QLabel#MutedText {
    color: #6E655B;
    font-size: 12px;
}

QLabel#FieldLabel {
    color: #3D3630;
    font-size: 12px;
    font-weight: 700;
}

/* Butonlar */
QPushButton {
    background-color: #FCF9F4;
    color: #2B2522;
    border: 1px solid #CFC5B4;
    border-radius: 7px;
    padding: 7px 14px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #EFE9DD;
    border-color: #B5A894;
}

QPushButton:pressed {
    background-color: #E5DDD0;
}

QPushButton:disabled {
    background-color: #EFECE6;
    color: #A69D92;
    border-color: #DFD8CC;
}

QPushButton#PrimaryBtn {
    background-color: #214234;
    color: #FAF7F0;
    border: 1px solid #193328;
}

QPushButton#PrimaryBtn:hover {
    background-color: #173025;
}

QPushButton#SuccessBtn {
    background-color: #2D5A3C;
    color: #FAF7F0;
    border: 1px solid #22462E;
}

QPushButton#SuccessBtn:hover {
    background-color: #22462E;
}

QPushButton#WarnBtn {
    background-color: #9E6B25;
    color: #FAF7F0;
    border: 1px solid #82571C;
}

QPushButton#WarnBtn:hover {
    background-color: #82571C;
}

QPushButton#DangerBtn {
    background-color: #8E2F24;
    color: #FAF7F0;
    border: 1px solid #73231A;
}

QPushButton#DangerBtn:hover {
    background-color: #73231A;
}

/* Form Girdileri & Takvim (QDateEdit / QCalendarWidget) */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTextEdit, QPlainTextEdit {
    background-color: #FFFFFF;
    color: #221E1C;
    border: 1px solid #CFC6B6;
    border-radius: 7px;
    padding: 7px 11px;
    selection-background-color: #214234;
    selection-color: #FAF7F0;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QPlainTextEdit:focus {
    border: 1.5px solid #214234;
    background-color: #FFFEFC;
}

QDateEdit:disabled {
    background-color: #F2EDE3;
    color: #9A9083;
}

QCalendarWidget QWidget {
    alternate-background-color: #F6F1E7;
    background-color: #FCF9F4;
    color: #221E1C;
}

QCalendarWidget QToolButton {
    background-color: #214234;
    color: #FAF7F0;
    border-radius: 5px;
    padding: 4px 8px;
    font-weight: 700;
}

QCalendarWidget QAbstractItemView:enabled {
    background-color: #FCF9F4;
    color: #221E1C;
    selection-background-color: #214234;
    selection-color: #FAF7F0;
}

/* Sağ Tık Bağlam Menüsü (QMenu), QSplitter, QStatusBar ve QProgressBar */
QMenu {
    background-color: #FCF9F4;
    color: #221E1C;
    border: 1px solid #C7BCAE;
    border-radius: 8px;
    padding: 5px;
}

QMenu::item {
    padding: 7px 22px 7px 12px;
    border-radius: 5px;
    font-weight: 600;
}

QMenu::item:selected {
    background-color: #214234;
    color: #FAF7F0;
}

QMenu::separator {
    height: 1px;
    background: #E2D9C8;
    margin: 4px 6px;
}

QSplitter::handle {
    background-color: #E2D9C8;
    width: 3px;
    height: 3px;
    margin: 2px;
    border-radius: 1px;
}

QSplitter::handle:hover {
    background-color: #B07D32;
}

QStatusBar {
    background-color: #EFE9DD;
    color: #574E44;
    border-top: 1px solid #D8CFC0;
    font-size: 11px;
    font-weight: 600;
    padding-left: 10px;
}

QProgressBar {
    background-color: #EAE3D5;
    border: 1px solid #D5CBB9;
    border-radius: 5px;
    text-align: center;
    color: #221E1C;
    font-size: 11px;
    font-weight: 700;
    min-height: 16px;
}

QProgressBar::chunk {
    background-color: #214234;
    border-radius: 4px;
}

QComboBox::drop-down {
    border: none;
    width: 26px;
}

QComboBox QAbstractItemView {
    background-color: #FCF9F4;
    color: #221E1C;
    border: 1px solid #C7BCAE;
    selection-background-color: #214234;
    selection-color: #FAF7F0;
    padding: 4px;
}

/* Tablolar */
QTableWidget {
    background-color: #FCF9F4;
    alternate-background-color: #F6F1E7;
    color: #221E1C;
    border: 1px solid #DED6C8;
    border-radius: 8px;
    gridline-color: #EAE3D5;
    selection-background-color: #E2ECE5;
    selection-color: #162B21;
    outline: 0;
}

QTableWidget::item {
    padding: 6px 10px;
    border-bottom: 1px solid #EDE6D9;
}

QTableWidget::item:selected {
    background-color: #DCE8E0;
    color: #14281E;
}

QHeaderView::section {
    background-color: #EFE9DD;
    color: #574E44;
    font-weight: 700;
    font-size: 11px;
    letter-spacing: 0.5px;
    text-transform: uppercase;
    padding: 9px 10px;
    border: none;
    border-bottom: 1.5px solid #D5CBB9;
    border-right: 1px solid #E4DDD0;
}

/* Kaydırma Çubukları */
QScrollBar:vertical {
    background: #F4EFE6;
    width: 10px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background: #CEC4B3;
    min-height: 26px;
    border-radius: 5px;
}

QScrollBar::handle:vertical:hover {
    background: #B2A692;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    background: #F4EFE6;
    height: 10px;
    margin: 0;
}

QScrollBar::handle:horizontal {
    background: #CEC4B3;
    min-width: 26px;
    border-radius: 5px;
}

QMessageBox {
    background-color: #FCF9F4;
}
"""

STATUS_FG_COLORS: dict[str, str] = {
    "Active": "#245C38",
    "Returned": "#245C38",
    "Paid": "#245C38",
    "Fulfilled": "#245C38",
    "Borrowed": "#8C5E1A",
    "Waived": "#7A631D",
    "Overdue": "#962B1F",
    "Suspended": "#962B1F",
    "Unpaid": "#962B1F",
    "Expired": "#9B4B1A",
    "Cancelled": "#756C63",
}


class KpiCard(QFrame):
    # Üst özet istatistik kartı bileşeni

    def __init__(
        self,
        icon_name: str,
        accent_hex: str = "#214234",
        badge_bg: str = "#E8EFEA",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.accent_hex = accent_hex
        self._anim: QVariantAnimation | None = None
        self.setObjectName("KpiCard")
        self.setStyleSheet(
            f"QFrame#KpiCard {{ background-color: #FCF9F4; border: 1px solid #DED6C8; "
            f"border-top: 3px solid {accent_hex}; border-radius: 10px; }}"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(13, 12, 13, 12)
        layout.setSpacing(5)

        top = QHBoxLayout()
        top.setSpacing(6)
        self.title_lbl = QLabel("")
        self.title_lbl.setObjectName("KpiTitle")

        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(28, 28)
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_lbl.setStyleSheet(
            f"background-color: {badge_bg}; border-radius: 7px; border: 1px solid #DED6C8;"
        )
        self.icon_lbl.setPixmap(fa_pixmap(icon_name, color=accent_hex, size=13))

        top.addWidget(self.title_lbl, 1)
        top.addWidget(self.icon_lbl)

        self.value_lbl = QLabel("0")
        self.value_lbl.setFont(serif_font(25, QFont.Weight.Bold))
        self.value_lbl.setStyleSheet(f"color: {accent_hex};")

        self.sub_lbl = QLabel("")
        self.sub_lbl.setObjectName("KpiSub")
        self.sub_lbl.setWordWrap(True)

        layout.addLayout(top)
        layout.addWidget(self.value_lbl)
        layout.addWidget(self.sub_lbl)

    def set_content(
        self,
        title: str,
        numeric_value: float,
        subtitle: str,
        is_currency: bool = False,
    ) -> None:
        self.title_lbl.setText(title)
        self.sub_lbl.setText(subtitle)
        if self._anim is not None:
            self._anim.stop()

        if is_currency:
            self._anim = animate_number(
                self,
                numeric_value,
                lambda val: self.value_lbl.setText(f"${val:,.2f}"),
            )
        else:
            self._anim = animate_number(
                self,
                numeric_value,
                lambda val: self.value_lbl.setText(f"{int(round(val))}"),
            )


class _SortableTableItem(QTableWidgetItem):
    # Sayısal UserRole değeri varsa sayısal, yoksa UTF-8 harf duyarsız metin sıralaması yap

    def __lt__(self, other: QTableWidgetItem) -> bool:
        my_val = self.data(Qt.ItemDataRole.UserRole)
        other_val = other.data(Qt.ItemDataRole.UserRole)
        if isinstance(my_val, (int, float)) and isinstance(other_val, (int, float)):
            return my_val < other_val
        return self.text().casefold() < other.text().casefold()


def btn_label(text: str) -> str:
    # QPushButton içinde '&' karakterinin kısayol çizgisine dönüşmesini önle
    return text.replace("&", "&&")


def make_table(column_count: int, stretch_cols: tuple[int, ...] = ()) -> QTableWidget:
    # Sıralanabilir, satır seçmeli ve temiz tipografili standart QTableWidget üret
    table = QTableWidget(0, column_count)
    table.setAlternatingRowColors(True)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(38)
    table.setSortingEnabled(False)
    table.setShowGrid(False)

    header = table.horizontalHeader()
    header.setStretchLastSection(False)
    header.setMinimumSectionSize(56)
    for col in range(column_count):
        mode = (
            QHeaderView.ResizeMode.Stretch
            if col in stretch_cols
            else QHeaderView.ResizeMode.ResizeToContents
        )
        header.setSectionResizeMode(col, mode)
    return table


def make_item(
    text: str,
    align: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
    bold: bool = False,
    color_hex: str | None = None,
    user_data: object = None,
    serif: bool = False,
) -> QTableWidgetItem:
    item = _SortableTableItem(text)
    item.setTextAlignment(align)
    if serif:
        item.setFont(serif_font(13, QFont.Weight.DemiBold if bold else QFont.Weight.Normal))
    elif bold:
        item.setFont(sans_font(13, QFont.Weight.Bold))
    if color_hex:
        item.setForeground(QColor(color_hex))
    if user_data is not None:
        item.setData(Qt.ItemDataRole.UserRole, user_data)
    return item


def make_status_item(raw_status: str, user_data: object = None) -> QTableWidgetItem:
    color = STATUS_FG_COLORS.get(raw_status, "#221E1C")
    label = f"● {gval(raw_status)}"
    return make_item(
        label,
        align=Qt.AlignmentFlag.AlignCenter,
        bold=True,
        color_hex=color,
        user_data=user_data if user_data is not None else raw_status,
    )


def show_info(parent: QWidget, title: str, message: str) -> None:
    QMessageBox.information(parent, title, message)


def show_error(parent: QWidget, title: str, message: str) -> None:
    QMessageBox.critical(parent, title, message)


def show_warning(parent: QWidget, title: str, message: str) -> None:
    QMessageBox.warning(parent, title, message)


def attach_context_menu(
    table: QTableWidget,
    builder: Callable[[QMenu], None],
) -> None:
    # QTableWidget satırlarına sağ tıklandığında satırı seçip özel QMenu aç
    table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    def _on_menu(pos: QPoint) -> None:
        idx = table.indexAt(pos)
        if not idx.isValid():
            return
        table.selectRow(idx.row())
        menu = QMenu(table)
        builder(menu)
        if menu.actions():
            menu.exec(table.viewport().mapToGlobal(pos))

    table.customContextMenuRequested.connect(_on_menu)


def add_menu_action(
    menu: QMenu,
    text: str,
    icon,
    callback: Callable[[], None],
) -> QAction:
    action = QAction(icon, text, menu)
    action.triggered.connect(lambda _checked=False: callback())
    menu.addAction(action)
    return action


def ask_confirm(parent: QWidget, title: str, message: str) -> bool:
    ans = QMessageBox.question(
        parent,
        title,
        message,
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    return ans == QMessageBox.StandardButton.Yes
