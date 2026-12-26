# Açık krem ve sıcak kahve tonlu minimalist tema, stil tanımları ve ortak bileşenler

from pathlib import Path
from typing import Callable

from PySide6.QtCore import (
    QEvent,
    QModelIndex,
    QObject,
    QPoint,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import QAction, QBrush, QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.gui.animations import animate_number
from src.gui.i18n import gt, gval
from src.gui.icons import fa_icon, fa_pixmap, sans_font, serif_font

CHEVRON_DOWN_URL = (
    Path(__file__).resolve().parent / "assets" / "chevron-down.svg"
).as_posix()

ROLE_RECORD_ID = int(Qt.ItemDataRole.UserRole)
ROLE_CHECKED = int(Qt.ItemDataRole.UserRole) + 1

TOKENS: dict[str, str] = {
    "canvas": "#FAF7F2",
    "surface": "#FFFFFF",
    "surface_alt": "#F7F3EC",
    "pill_active": "#F2EAE0",
    "pill_border": "#E4D7C5",
    "border": "#EAE3D8",
    "border_strong": "#D7CCBC",
    "ink": "#2E251E",
    "muted": "#8A7D70",
    "accent": "#5B4431",
    "accent_hover": "#463324",
    "amber": "#B08247",
    "sage": "#447454",
    "terracotta": "#B34B3E",
}

APP_STYLESHEET = """
QMainWindow, QDialog {
    background-color: #FAF7F2;
    color: #2E251E;
    font-family: "Plus Jakarta Sans", "Segoe UI", sans-serif;
    font-size: 13px;
}

QWidget {
    color: #2E251E;
    font-family: "Plus Jakarta Sans", "Segoe UI", sans-serif;
    font-size: 13px;
}

/* Açık Beyaz Minimalist Sol Menü */
QFrame#Sidebar {
    background-color: #FFFFFF;
    border-right: 1px dashed #E4DBCE;
}

QLabel#BrandTitle {
    color: #463324;
    font-family: "Lora", Georgia, serif;
    font-size: 16px;
    font-weight: 700;
    letter-spacing: 0.1px;
}

QLabel#BrandSub {
    color: #9A8D7F;
    font-size: 11px;
}

QLabel#NavSection {
    color: #A89C8E;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.1px;
    padding-left: 12px;
    padding-top: 4px;
}

QPushButton[nav="true"] {
    background-color: transparent;
    color: #7D7063;
    text-align: left;
    padding: 0px 12px 0px 13px;
    border-radius: 10px;
    border: 1px solid transparent;
    font-size: 13px;
    font-weight: 600;
}

QPushButton[nav="true"]:hover {
    background-color: #F7F2EA;
    color: #3E2F23;
}

QPushButton[nav="true"]:checked {
    background-color: #F2EAE0;
    color: #3E2F23;
    border: 1px solid #E4D7C5;
}

QPushButton#SidebarUtilBtn {
    background-color: #FAF7F2;
    color: #6B5E51;
    border: 1px solid #EAE3D8;
    border-radius: 9px;
    padding: 0px 12px 0px 13px;
    text-align: left;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#SidebarUtilBtn:hover {
    background-color: #F2EAE0;
    color: #3E2F23;
    border-color: #DBCBB6;
}

/* Üst Başlık Çubuğu */
QFrame#TopBar {
    background-color: #FFFFFF;
    border-bottom: 1px solid #EFE9DF;
}

QLabel#PageTitle {
    color: #2E251E;
    font-family: "Lora", Georgia, serif;
    font-size: 20px;
    font-weight: 700;
}

QLabel#RoleBadgeAdmin {
    background-color: #EEF4F0;
    color: #376145;
    border: 1px solid #C6DBC9;
    border-radius: 11px;
    padding: 4px 12px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#RoleBadgeManager {
    background-color: #F7EFE0;
    color: #8C622B;
    border: 1px solid #E4CFAF;
    border-radius: 11px;
    padding: 4px 12px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#DbBadge {
    background-color: #F7F3EC;
    color: #6B5E51;
    border: 1px solid #E8E0D4;
    border-radius: 11px;
    padding: 4px 12px;
    font-size: 11px;
    font-weight: 600;
}

QLabel#CountBadge {
    background-color: #F2EAE0;
    color: #5B4431;
    border: 1px solid #E4D7C5;
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
}

/* Kartlar ve Paneller */
QFrame#Card {
    background-color: #FFFFFF;
    border: 1px solid #EAE3D8;
    border-radius: 12px;
}

QFrame#SubCard {
    background-color: #FAF7F2;
    border: 1px solid #ECE5DA;
    border-radius: 10px;
}

QFrame#KpiCard {
    background-color: #FFFFFF;
    border: 1px solid #EAE3D8;
    border-radius: 12px;
}

QLabel#KpiTitle {
    color: #8A7D70;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.6px;
}

QLabel#KpiSub {
    color: #8A7D70;
    font-size: 11px;
}

QLabel#SectionTitle {
    color: #2E251E;
    font-family: "Lora", Georgia, serif;
    font-size: 15px;
    font-weight: 700;
}

QLabel#MutedText {
    color: #8A7D70;
    font-size: 12px;
}

QLabel#FieldLabel {
    color: #4A3E35;
    font-size: 12px;
    font-weight: 700;
}

/* Butonlar */
QPushButton {
    background-color: #FFFFFF;
    color: #3E2F23;
    border: 1px solid #E2D9CC;
    border-radius: 9px;
    padding: 7px 14px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #F5EFE6;
    border-color: #D2C3AE;
}

QPushButton:pressed {
    background-color: #ECE2D4;
}

QPushButton:disabled {
    background-color: #F5F1EB;
    color: #B2A699;
    border-color: #EAE3D8;
}

QPushButton#PrimaryBtn {
    background-color: #5B4431;
    color: #FFFFFF;
    border: 1px solid #4A3727;
}

QPushButton#PrimaryBtn:hover {
    background-color: #463324;
}

QPushButton#SuccessBtn {
    background-color: #447454;
    color: #FFFFFF;
    border: 1px solid #376145;
}

QPushButton#SuccessBtn:hover {
    background-color: #376145;
}

QPushButton#WarnBtn {
    background-color: #B08247;
    color: #FFFFFF;
    border: 1px solid #966D39;
}

QPushButton#WarnBtn:hover {
    background-color: #966D39;
}

QPushButton#DangerBtn {
    background-color: #B34B3E;
    color: #FFFFFF;
    border: 1px solid #963C31;
}

QPushButton#DangerBtn:hover {
    background-color: #963C31;
}

/* Form Girdileri, Açılır Listeler ve Takvim */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTextEdit, QPlainTextEdit {
    background-color: #F7F3EC;
    color: #2E251E;
    border: 1px solid #E6DEC9;
    border-radius: 9px;
    padding: 7px 11px;
    selection-background-color: #5B4431;
    selection-color: #FFFFFF;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QPlainTextEdit:focus {
    border: 1.5px solid #8C6A4A;
    background-color: #FFFFFF;
}

QComboBox QLineEdit {
    border: none;
    background: transparent;
    padding: 0px;
    margin: 0px;
}

QComboBox QLineEdit:focus {
    border: none;
    background: transparent;
}

QComboBox::drop-down, QDateEdit::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    border: none;
    width: 28px;
    background: transparent;
}

QComboBox::down-arrow, QDateEdit::down-arrow {
    image: url("__CHEVRON_DOWN__");
    width: 13px;
    height: 13px;
}

QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {
    border: none;
    background: transparent;
    width: 20px;
}

QDateEdit:disabled {
    background-color: #F4EFE7;
    color: #A69A8D;
}

QCalendarWidget QWidget {
    alternate-background-color: #FAF7F2;
    background-color: #FFFFFF;
    color: #2E251E;
}

QCalendarWidget QToolButton {
    background-color: #5B4431;
    color: #FFFFFF;
    border-radius: 6px;
    padding: 4px 8px;
    font-weight: 700;
}

QCalendarWidget QAbstractItemView:enabled {
    background-color: #FFFFFF;
    color: #2E251E;
    selection-background-color: #5B4431;
    selection-color: #FFFFFF;
}

/* Sağ Tık Bağlam Menüsü, QSplitter ve QStatusBar */
QMenu {
    background-color: #FFFFFF;
    color: #2E251E;
    border: 1px solid #E2D9CC;
    border-radius: 10px;
    padding: 5px;
}

QMenu::item {
    padding: 7px 22px 7px 12px;
    border-radius: 6px;
    font-weight: 600;
}

QMenu::item:selected {
    background-color: #F2EAE0;
    color: #3E2F23;
}

QMenu::separator {
    height: 1px;
    background: #EFE8DC;
    margin: 4px 6px;
}

QSplitter::handle {
    background-color: #EAE3D8;
    width: 3px;
    height: 3px;
    margin: 2px;
    border-radius: 1px;
}

QSplitter::handle:hover {
    background-color: #B08247;
}

QStatusBar {
    background-color: #FFFFFF;
    color: #8A7D70;
    border-top: 1px solid #EFE9DF;
    font-size: 11px;
    font-weight: 600;
    padding-left: 12px;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #2E251E;
    border: 1px solid #E2D9CC;
    selection-background-color: #F2EAE0;
    selection-color: #3E2F23;
    padding: 4px;
    outline: 0;
}

/* Tablolar */
QTableWidget {
    background-color: #FFFFFF;
    alternate-background-color: #FCF9F4;
    color: #2E251E;
    border: 1px solid #EFE8DC;
    border-radius: 10px;
    gridline-color: #F2ECE2;
    selection-background-color: #F2EAE0;
    outline: 0;
}

QTableWidget::item {
    padding: 6px 10px;
    border-bottom: 1px solid #F4EFE7;
}

QTableWidget::item:selected {
    background-color: #F2EAE0;
}

QHeaderView::section {
    background-color: #FAF7F2;
    color: #8A7D70;
    font-weight: 700;
    font-size: 11px;
    letter-spacing: 0.4px;
    text-transform: uppercase;
    padding: 9px 10px;
    border: none;
    border-bottom: 1px solid #EAE3D8;
    border-right: 1px solid #F2ECE2;
}

/* Kaydırma Çubukları */
QScrollBar:vertical {
    background: #FAF7F2;
    width: 9px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background: #DDD3C5;
    min-height: 26px;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover {
    background: #C4B6A3;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    background: #FAF7F2;
    height: 9px;
    margin: 0;
}

QScrollBar::handle:horizontal {
    background: #DDD3C5;
    min-width: 26px;
    border-radius: 4px;
}

QMessageBox {
    background-color: #FFFFFF;
}
""".replace("__CHEVRON_DOWN__", CHEVRON_DOWN_URL)

STATUS_FG_COLORS: dict[str, str] = {
    "Active": "#447454",
    "Returned": "#447454",
    "Paid": "#447454",
    "Fulfilled": "#447454",
    "Borrowed": "#9C7036",
    "Waived": "#8A7136",
    "Overdue": "#B34B3E",
    "Suspended": "#B34B3E",
    "Unpaid": "#B34B3E",
    "Expired": "#A65A34",
    "Cancelled": "#8A7D70",
}


def segment_button_style(active: bool) -> str:
    # Sekme geçiş düğmeleri için ortak yumuşak hap stili
    if active:
        return (
            "background-color: #F2EAE0; color: #3E2F23; border: 1px solid #DFD1BE; "
            "padding: 8px 15px; border-radius: 9px; font-weight: 700;"
        )
    return (
        "background-color: #FFFFFF; color: #7D7063; border: 1px solid #EAE3D8; "
        "padding: 8px 15px; border-radius: 9px; font-weight: 600;"
    )


def paint_checkbox_glyph(
    painter: QPainter,
    x: float,
    y: float,
    box: float,
    state: Qt.CheckState,
    hovered: bool = False,
    enabled: bool = True,
) -> None:
    # Hem form içi ModernCheckBox hem tablo satır delegesi için ortak vektör kutucuk çizimi
    rect = QRectF(x, y, box, box)
    checked_or_partial = state in (
        Qt.CheckState.Checked,
        Qt.CheckState.PartiallyChecked,
    )

    if not enabled:
        bg = QColor("#EFEAE2")
        border = QColor("#DCD3C7")
    elif checked_or_partial:
        bg = QColor("#463324" if hovered else "#5B4431")
        border = bg
    else:
        bg = QColor("#FAF5ED" if hovered else "#FFFFFF")
        border = QColor("#8C6A4A" if hovered else "#CFC4B4")

    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(bg)
    painter.setPen(QPen(border, 1.5))
    painter.drawRoundedRect(rect, 5.0, 5.0)

    if state == Qt.CheckState.Checked:
        pen = QPen(QColor("#FFFFFF"), 2.1)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        path = QPainterPath()
        path.moveTo(x + box * 0.245, y + box * 0.52)
        path.lineTo(x + box * 0.43, y + box * 0.705)
        path.lineTo(x + box * 0.76, y + box * 0.315)
        painter.drawPath(path)
    elif state == Qt.CheckState.PartiallyChecked:
        pen = QPen(QColor("#FFFFFF"), 2.2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(
            int(x + 4.5),
            int(y + box / 2.0),
            int(x + box - 4.5),
            int(y + box / 2.0),
        )
    painter.restore()


class KpiCard(QFrame):
    # Üst özet istatistik kartı bileşeni

    def __init__(
        self,
        icon_name: str,
        accent_hex: str = "#5B4431",
        badge_bg: str = "#F5EFE6",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.accent_hex = accent_hex
        self._anim: QVariantAnimation | None = None
        self.setObjectName("KpiCard")
        self.setStyleSheet(
            "QFrame#KpiCard { background-color: #FFFFFF; border: 1px solid #EAE3D8; "
            "border-radius: 12px; }"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 13, 14, 13)
        layout.setSpacing(5)

        top = QHBoxLayout()
        top.setSpacing(6)
        self.title_lbl = QLabel("")
        self.title_lbl.setObjectName("KpiTitle")

        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(30, 30)
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_lbl.setStyleSheet(
            f"background-color: {badge_bg}; border-radius: 8px; border: 1px solid #EFE8DC;"
        )
        self.icon_lbl.setPixmap(fa_pixmap(icon_name, color=accent_hex, size=15))

        top.addWidget(self.title_lbl, 1)
        top.addWidget(self.icon_lbl)

        self.value_lbl = QLabel("0")
        self.value_lbl.setFont(serif_font(24, QFont.Weight.Bold))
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


class _CheckboxSortItem(QTableWidgetItem):
    # 0. sütunda kayıt ID ve işaret durumunu taşıyan, sıralamada bozulmayan hücre öğesi

    def __init__(self, record_id: int) -> None:
        super().__init__("")
        self.setData(ROLE_RECORD_ID, int(record_id))
        self.setData(ROLE_CHECKED, False)
        self.setFlags(Qt.ItemFlag.ItemIsEnabled)

    def __lt__(self, other: QTableWidgetItem) -> bool:
        my_chk = 0 if bool(self.data(ROLE_CHECKED)) else 1
        ot_chk = 0 if bool(other.data(ROLE_CHECKED)) else 1
        if my_chk != ot_chk:
            return my_chk < ot_chk
        return int(self.data(ROLE_RECORD_ID) or 0) < int(other.data(ROLE_RECORD_ID) or 0)


def btn_label(text: str) -> str:
    # QPushButton içinde '&' karakterinin kısayol çizgisine dönüşmesini önle
    return text.replace("&", "&&")


def make_table(column_count: int, stretch_cols: tuple[int, ...] = ()) -> QTableWidget:
    # Sıralanabilir ve temiz tipografili standart QTableWidget üret
    table = QTableWidget(0, column_count)
    table.setAlternatingRowColors(True)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
    table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(38)
    table.setSortingEnabled(False)
    table.setShowGrid(False)

    header = table.horizontalHeader()
    header.setStretchLastSection(False)
    header.setMinimumSectionSize(44)
    for col in range(column_count):
        mode = (
            QHeaderView.ResizeMode.Stretch
            if col in stretch_cols
            else QHeaderView.ResizeMode.ResizeToContents
        )
        header.setSectionResizeMode(col, mode)
    return table


def enable_checkbox_column(table: QTableWidget) -> None:
    # 0. sütunu sabit 42px genişliğinde checkbox seçim sütunu yap
    header = table.horizontalHeader()
    header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
    table.setColumnWidth(0, 42)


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
    color = STATUS_FG_COLORS.get(raw_status, "#2E251E")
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
    # QTableWidget satırlarına sağ tıklandığında satırı checkbox üzerinden seçip QMenu aç
    table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    def _on_menu(pos: QPoint) -> None:
        idx = table.indexAt(pos)
        if not idx.isValid():
            return
        sel_bar: TableSelectionBar | None = getattr(table, "_selection_bar", None)
        if sel_bar is not None:
            sel_bar.ensure_context_row(idx.row())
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


class ModernCheckBox(QCheckBox):
    # Temaya uygun yumuşak köşeli, 2x keskin vektör tik/çizgi çizen özel checkbox

    BOX_SIZE = 18

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setMinimumHeight(24)

    def sizeHint(self) -> QSize:
        fm = self.fontMetrics()
        if not self.text():
            return QSize(self.BOX_SIZE + 6, max(24, self.BOX_SIZE + 6))
        w = self.BOX_SIZE + 14 + fm.horizontalAdvance(self.text())
        h = max(24, fm.height() + 6)
        return QSize(w, h)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        box = float(self.BOX_SIZE)
        y = (self.height() - box) / 2.0
        x = 1.0 if self.text() else (self.width() - box) / 2.0

        paint_checkbox_glyph(
            painter,
            x=x,
            y=y,
            box=box,
            state=self.checkState(),
            hovered=self.underMouse() and self.isEnabled(),
            enabled=self.isEnabled(),
        )

        if self.text():
            text_x = int(x + box + 8)
            text_rect = QRect(text_x, 0, max(0, self.width() - text_x), self.height())
            painter.setFont(self.font())
            painter.setPen(QColor("#2E251E" if self.isEnabled() else "#A89C8E"))
            painter.drawText(
                text_rect,
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                self.text(),
            )
        painter.end()


class _CheckboxTableDelegate(QStyledItemDelegate):
    # Hücre widget'ı kullanmadan 0. sütuna vektör checkbox ve seçili satırlara sıcak vurgu çizen delege

    BOX_SIZE = 18.0

    def __init__(self, sel_bar: "TableSelectionBar", table: QTableWidget) -> None:
        super().__init__(table)
        self.sel_bar = sel_bar
        self.table = table

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex,
    ) -> None:
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.state &= ~(QStyle.StateFlag.State_Selected | QStyle.StateFlag.State_HasFocus)

        row = index.row()
        row_checked = self.sel_bar.is_row_checked(row)
        row_hovered = self.sel_bar.hovered_row == row

        bg_color: QColor | None = None
        if row_checked:
            bg_color = QColor("#EDE3D5" if row_hovered else "#F3EAE0")
        elif row_hovered:
            bg_color = QColor("#F8F3EB")

        if bg_color is not None:
            painter.fillRect(opt.rect, bg_color)
            opt.backgroundBrush = QBrush(bg_color)

        if index.column() == 0:
            if bg_color is None:
                alt = (row % 2 == 1) and self.table.alternatingRowColors()
                painter.fillRect(opt.rect, QColor("#FCF9F4" if alt else "#FFFFFF"))
            painter.save()
            painter.setPen(QPen(QColor("#E6D9C7" if row_checked else "#F4EFE7"), 1.0))
            painter.drawLine(
                opt.rect.left(),
                opt.rect.bottom(),
                opt.rect.right(),
                opt.rect.bottom(),
            )
            painter.restore()

            x = opt.rect.x() + (opt.rect.width() - self.BOX_SIZE) / 2.0
            y = opt.rect.y() + (opt.rect.height() - self.BOX_SIZE) / 2.0
            paint_checkbox_glyph(
                painter,
                x=x,
                y=y,
                box=self.BOX_SIZE,
                state=Qt.CheckState.Checked if row_checked else Qt.CheckState.Unchecked,
                hovered=row_hovered,
                enabled=True,
            )
            return

        super().paint(painter, opt, index)


class TableSelectionBar(QFrame):
    # Tüm tablo seçimlerini tek bir vektör checkbox sistemi üzerinden yöneten Google Mail tarzı seçim çubuğu

    selectionChanged = Signal(list)

    def __init__(
        self,
        table: QTableWidget,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.table = table
        self._bulk_buttons: list[tuple[QPushButton, str]] = []
        self._check_order: list[int] = []
        self._syncing = False
        self._suppress_click = False
        self.hovered_row: int = -1

        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.table.setMouseTracking(True)
        self.table.viewport().setMouseTracking(True)
        self.table.viewport().installEventFilter(self)
        self._delegate = _CheckboxTableDelegate(self, self.table)
        self.table.setItemDelegate(self._delegate)
        setattr(self.table, "_selection_bar", self)

        self.table.cellClicked.connect(self._on_cell_clicked)
        self.table.cellDoubleClicked.connect(self._on_cell_double_clicked)

        self.setObjectName("SubCard")
        self.setStyleSheet(
            "QFrame#SubCard { background-color: #FAF6F0; border: 1px solid #EAE0D2; border-radius: 9px; }"
        )

        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(10, 6, 10, 6)
        self._layout.setSpacing(8)

        self.master_chk = ModernCheckBox("")
        self.master_chk.setTristate(True)
        self.master_chk.setFixedWidth(24)
        self.master_chk.clicked.connect(self._on_master_clicked)

        self.count_lbl = QLabel("")
        self.count_lbl.setStyleSheet("color: #5B4431; font-size: 12px; font-weight: 700;")

        self.btn_select_all = QPushButton()
        self.btn_select_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_select_all.setStyleSheet(
            "padding: 4px 10px; font-size: 11.5px; border-radius: 7px;"
        )
        self.btn_select_all.clicked.connect(self.select_all)

        self.btn_clear_sel = QPushButton()
        self.btn_clear_sel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_sel.setStyleSheet(
            "padding: 4px 10px; font-size: 11.5px; border-radius: 7px;"
        )
        self.btn_clear_sel.clicked.connect(self.clear_selection)

        self._layout.addWidget(self.master_chk)
        self._layout.addWidget(self.count_lbl)
        self._layout.addWidget(self.btn_select_all)
        self._layout.addWidget(self.btn_clear_sel)
        self._layout.addStretch()

        self.retranslate_ui()
        self._refresh_bar_state(emit_signal=False)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self.table.viewport():
            etype = event.type()
            if etype == QEvent.Type.MouseMove:
                pos = event.position().toPoint()  # type: ignore[attr-defined]
                idx = self.table.indexAt(pos)
                new_row = idx.row() if idx.isValid() else -1
                self.table.viewport().setCursor(
                    Qt.CursorShape.PointingHandCursor
                    if idx.isValid()
                    else Qt.CursorShape.ArrowCursor
                )
                if new_row != self.hovered_row:
                    self.hovered_row = new_row
                    self.table.viewport().update()
            elif etype == QEvent.Type.Leave:
                if self.hovered_row != -1:
                    self.hovered_row = -1
                    self.table.viewport().update()
        return super().eventFilter(watched, event)

    def add_bulk_action(
        self,
        label_key: str,
        icon_name: str,
        callback: Callable[[list[int]], None],
        object_name: str = "",
        icon_color: str = "#5B4431",
    ) -> QPushButton:
        btn = QPushButton()
        if object_name:
            btn.setObjectName(object_name)
        btn.setIcon(fa_icon(icon_name, icon_color, 13))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet("padding: 4px 11px; font-size: 11.5px; border-radius: 7px;")
        btn.clicked.connect(lambda _c=False: callback(self.selected_ids()))
        self._bulk_buttons.append((btn, label_key))
        self._layout.addWidget(btn)
        btn.setText(gt(label_key))
        btn.setVisible(bool(self.selected_ids()))
        return btn

    def retranslate_ui(self) -> None:
        self.btn_select_all.setText(gt("sel_all"))
        self.btn_clear_sel.setText(gt("sel_clear"))
        for btn, key in self._bulk_buttons:
            btn.setText(gt(key))
        self._refresh_bar_state(emit_signal=False)

    def clear_rows(self) -> None:
        self._check_order.clear()
        self.hovered_row = -1
        self._refresh_bar_state()

    def attach_row_checkbox(self, row: int, record_id: int) -> None:
        self.table.setItem(row, 0, _CheckboxSortItem(int(record_id)))
        self._refresh_bar_state(emit_signal=False)

    def row_record_id(self, row: int) -> int | None:
        if row < 0 or row >= self.table.rowCount():
            return None
        item = self.table.item(row, 0)
        if item is None:
            return None
        val = item.data(ROLE_RECORD_ID)
        return int(val) if val is not None else None

    def is_row_checked(self, row: int) -> bool:
        if row < 0 or row >= self.table.rowCount():
            return False
        item = self.table.item(row, 0)
        return bool(item is not None and item.data(ROLE_CHECKED))

    def set_row_checked(self, row: int, checked: bool, refresh: bool = True) -> None:
        if row < 0 or row >= self.table.rowCount():
            return
        item = self.table.item(row, 0)
        if item is None:
            return
        rid = int(item.data(ROLE_RECORD_ID))
        item.setData(ROLE_CHECKED, bool(checked))
        if checked:
            if rid in self._check_order:
                self._check_order.remove(rid)
            self._check_order.append(rid)
        elif rid in self._check_order:
            self._check_order.remove(rid)
        if refresh:
            self.table.viewport().update()
            self._refresh_bar_state()

    def toggle_row(self, row: int) -> None:
        self.set_row_checked(row, not self.is_row_checked(row), refresh=True)

    def select_only_row(self, row: int) -> None:
        if row < 0 or row >= self.table.rowCount():
            return
        self._check_order.clear()
        for r in range(self.table.rowCount()):
            self.set_row_checked(r, r == row, refresh=False)
        self.table.viewport().update()
        self._refresh_bar_state()

    def ensure_context_row(self, row: int) -> None:
        if not self.is_row_checked(row):
            self.select_only_row(row)

    def set_id_checked(self, record_id: int, checked: bool = True) -> None:
        target = int(record_id)
        for r in range(self.table.rowCount()):
            if self.row_record_id(r) == target:
                self.set_row_checked(r, checked, refresh=True)
                return

    def selected_ids(self) -> list[int]:
        ids: list[int] = []
        for r in range(self.table.rowCount()):
            item = self.table.item(r, 0)
            if item is not None and bool(item.data(ROLE_CHECKED)):
                ids.append(int(item.data(ROLE_RECORD_ID)))
        return ids

    def active_id(self) -> int | None:
        current_set = set(self.selected_ids())
        for rid in reversed(self._check_order):
            if rid in current_set:
                return rid
        ids = self.selected_ids()
        return ids[0] if ids else None

    def require_single_id(self, parent: QWidget) -> int | None:
        ids = self.selected_ids()
        if not ids:
            show_warning(parent, gt("sel_required_t"), gt("sel_required_m"))
            return None
        if len(ids) > 1:
            show_warning(parent, gt("sel_single_only_t"), gt("sel_single_only_m"))
            return None
        return ids[0]

    def require_ids(self, parent: QWidget) -> list[int]:
        ids = self.selected_ids()
        if not ids:
            show_warning(parent, gt("sel_required_t"), gt("sel_required_m"))
        return ids

    def select_all(self) -> None:
        self._check_order.clear()
        for r in range(self.table.rowCount()):
            self.set_row_checked(r, True, refresh=False)
        self.table.viewport().update()
        self._refresh_bar_state()

    def clear_selection(self) -> None:
        self._check_order.clear()
        for r in range(self.table.rowCount()):
            self.set_row_checked(r, False, refresh=False)
        self.table.viewport().update()
        self._refresh_bar_state()

    def _on_master_clicked(self) -> None:
        total = self.table.rowCount()
        if len(self.selected_ids()) < total and total > 0:
            self.select_all()
        else:
            self.clear_selection()

    def _on_cell_clicked(self, row: int, _col: int) -> None:
        if self._suppress_click:
            return
        self.toggle_row(row)

    def _on_cell_double_clicked(self, row: int, _col: int) -> None:
        self._suppress_click = True
        self.select_only_row(row)
        QTimer.singleShot(40, self._clear_click_suppression)

    def _clear_click_suppression(self) -> None:
        self._suppress_click = False

    def _refresh_bar_state(self, emit_signal: bool = True) -> None:
        total = self.table.rowCount()
        selected = self.selected_ids()
        cnt = len(selected)

        self._syncing = True
        if cnt == 0:
            self.master_chk.setCheckState(Qt.CheckState.Unchecked)
        elif cnt == total and total > 0:
            self.master_chk.setCheckState(Qt.CheckState.Checked)
        else:
            self.master_chk.setCheckState(Qt.CheckState.PartiallyChecked)
        self._syncing = False

        has_sel = cnt > 0
        self.count_lbl.setText(gt("sel_count", cnt=cnt) if has_sel else gt("sel_none"))
        self.btn_select_all.setVisible(total > 0 and cnt < total)
        self.btn_clear_sel.setVisible(has_sel)
        for btn, _key in self._bulk_buttons:
            btn.setVisible(has_sel)

        if emit_signal and not self._syncing:
            self.selectionChanged.emit(selected)
