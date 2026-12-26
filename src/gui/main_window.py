# Ana masaüstü penceresi, sıfır kaymalı overlay hover yan menü ve klavye kısayolları

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QKeySequence, QResizeEvent, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from src.gui.animations import GlidingSidebarBar, HoverSidebar, fade_in_widget
from src.gui.books_tab import BooksTab
from src.gui.dashboard_tab import DashboardTab
from src.gui.i18n import gt, toggle_lang
from src.gui.icons import fa_icon, fa_pixmap
from src.gui.loans_tab import LoansTab
from src.gui.members_tab import MembersTab
from src.gui.res_fines_tab import ReservationsFinesTab
from src.gui.theme import TOKENS, btn_label


class MainWindow(QMainWindow):
    # LAU Dormitory System ana masaüstü penceresi

    SIDEBAR_EXPANDED_W = 244
    SIDEBAR_COLLAPSED_W = 72

    NAV_ICONS: dict[str, str] = {
        "dashboard": "gauge-high",
        "books": "book-open",
        "members": "users",
        "loans": "right-left",
        "res_fines": "bookmark",
    }

    def __init__(self, role: str = "admin", db_info: dict | None = None) -> None:
        super().__init__()
        self.role = role
        self.db_info = db_info or {}
        self.switch_role_requested = False

        self.setMinimumSize(1160, 740)
        self.resize(1320, 820)

        self._nav_buttons: dict[str, QPushButton] = {}
        self._pages: dict[str, QWidget] = {}
        self._current_key = "dashboard"

        self._build_ui()
        self._bind_shortcuts()
        self.retranslate_ui()
        self.navigate_to("dashboard", animate=False)
        QTimer.singleShot(40, self._sync_gliding_bar)

    @property
    def sidebar_collapsed(self) -> bool:
        return not self.sidebar.is_expanded

    def _build_ui(self) -> None:
        self._central = QWidget()
        self.setCentralWidget(self._central)
        outer = QHBoxLayout(self._central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Sol kenarda sabit 72px boşluk tutucu (overlay menü açıldığında sağ içerik hiç kaymaz)
        self._rail_spacer = QWidget()
        self._rail_spacer.setFixedWidth(self.SIDEBAR_COLLAPSED_W)
        outer.addWidget(self._rail_spacer)

        # Sağ İçerik Alanı (TopBar + QStackedWidget)
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        topbar = QFrame()
        topbar.setObjectName("TopBar")
        topbar.setFixedHeight(62)
        tb_layout = QHBoxLayout(topbar)
        tb_layout.setContentsMargins(24, 0, 24, 0)
        tb_layout.setSpacing(12)

        self.page_title_lbl = QLabel()
        self.page_title_lbl.setObjectName("PageTitle")

        self.role_badge_lbl = QLabel()
        self.role_badge_lbl.setFixedHeight(28)
        self.role_badge_lbl.setObjectName("RoleBadgeAdmin")

        self.db_badge_lbl = QLabel()
        self.db_badge_lbl.setFixedHeight(28)
        self.db_badge_lbl.setObjectName("DbBadge")

        self.btn_lang = QPushButton()
        self.btn_lang.setIcon(fa_icon("globe", TOKENS["accent"], 14))
        self.btn_lang.setIconSize(QSize(14, 14))
        self.btn_lang.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_lang.clicked.connect(self._on_toggle_lang)

        tb_layout.addWidget(self.page_title_lbl)
        tb_layout.addWidget(self.role_badge_lbl, 0, Qt.AlignmentFlag.AlignVCenter)
        tb_layout.addStretch()
        tb_layout.addWidget(self.db_badge_lbl, 0, Qt.AlignmentFlag.AlignVCenter)
        tb_layout.addWidget(self.btn_lang, 0, Qt.AlignmentFlag.AlignVCenter)

        right_layout.addWidget(topbar)

        self.stack = QStackedWidget()
        self._register_pages()
        right_layout.addWidget(self.stack, 1)

        outer.addWidget(right_container, 1)

        # 1. Mouse üzerine gelince sağ içeriği kaydırmadan açılan overlay beyaz yan menü
        self.sidebar = HoverSidebar(
            collapsed_width=self.SIDEBAR_COLLAPSED_W,
            expanded_width=self.SIDEBAR_EXPANDED_W,
            duration_ms=240,
            parent=self._central,
        )
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.move(0, 0)
        self.sidebar.labelsVisibleChanged.connect(self._on_sidebar_labels_changed)

        self._sb_layout = QVBoxLayout(self.sidebar)
        self._sb_layout.setContentsMargins(14, 18, 14, 16)
        self._sb_layout.setSpacing(5)

        brand_row = QHBoxLayout()
        brand_row.setContentsMargins(3, 0, 0, 0)
        brand_row.setSpacing(11)
        self.emblem = QLabel()
        self.emblem.setFixedSize(38, 38)
        self.emblem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.emblem.setStyleSheet(
            "background-color: #F2EAE0; border: 1px solid #E4D7C5; border-radius: 10px;"
        )
        self.emblem.setPixmap(fa_pixmap("brand-owl", color=TOKENS["accent"], size=22))

        brand_col = QVBoxLayout()
        brand_col.setContentsMargins(0, 0, 0, 0)
        brand_col.setSpacing(1)
        self.brand_title_lbl = QLabel()
        self.brand_title_lbl.setObjectName("BrandTitle")
        self.brand_sub_lbl = QLabel()
        self.brand_sub_lbl.setObjectName("BrandSub")
        brand_col.addWidget(self.brand_title_lbl)
        brand_col.addWidget(self.brand_sub_lbl)

        brand_row.addWidget(self.emblem)
        brand_row.addLayout(brand_col, 1)
        self._sb_layout.addLayout(brand_row)
        self._sb_layout.addSpacing(12)

        # Sabit yükseklikli bölüm başlıkları (daraltılınca ikonlar dikeyde hiç oynamaz)
        self.sec_main_lbl = QLabel()
        self.sec_main_lbl.setObjectName("NavSection")
        self.sec_main_lbl.setFixedHeight(22)
        self._sb_layout.addWidget(self.sec_main_lbl)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)

        main_items = [
            ("dashboard", "nav_dashboard"),
            ("books", "nav_books"),
            ("members", "nav_members"),
            ("loans", "nav_loans"),
            ("res_fines", "nav_res_fines"),
        ]
        for key, label_key in main_items:
            self._sb_layout.addWidget(self._create_nav_button(key, label_key))

        self._sb_layout.addStretch()

        self.btn_switch_role = QPushButton()
        self.btn_switch_role.setObjectName("SidebarUtilBtn")
        self.btn_switch_role.setFixedHeight(38)
        self.btn_switch_role.setIcon(fa_icon("arrow-right-from-bracket", TOKENS["muted"], 16))
        self.btn_switch_role.setIconSize(QSize(16, 16))
        self.btn_switch_role.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_switch_role.clicked.connect(self._on_switch_role)
        self._sb_layout.addWidget(self.btn_switch_role)

        # Aktif sekmeyi takip eden yumuşak gösterge çubuğu
        self.gliding_bar = GlidingSidebarBar(self.sidebar)
        self.sidebar.raise_()

        # Alt Durum Çubuğu
        self.status_bar = QStatusBar(self)
        self.status_bar.setSizeGripEnabled(True)
        self.setStatusBar(self.status_bar)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.sidebar.setFixedHeight(self._central.height())
        self.sidebar.raise_()

    def _bind_shortcuts(self) -> None:
        # Klavye kısayolları: Ctrl+B (Yan Menüyü Sabitle/Daralt), F5 (Yenile), Ctrl+L (Dil), Ctrl+1..7
        QShortcut(QKeySequence("Ctrl+B"), self).activated.connect(
            lambda: self.toggle_sidebar(animate=True)
        )
        QShortcut(QKeySequence("F5"), self).activated.connect(self.refresh_all_pages)
        QShortcut(QKeySequence("Ctrl+L"), self).activated.connect(self._on_toggle_lang)
        ordered_keys = ["dashboard", "books", "members", "loans", "res_fines"]
        for idx, key in enumerate(ordered_keys, start=1):
            QShortcut(QKeySequence(f"Ctrl+{idx}"), self).activated.connect(
                lambda k=key: self.navigate_to(k)
            )

    def toggle_sidebar(self, animate: bool = True) -> None:
        # Klavye kısayolu veya test için yan menüyü sabitleyerek aç/kapat
        self.sidebar.set_pinned(not self.sidebar.is_expanded, animate=animate)

    def _on_sidebar_labels_changed(self, visible: bool) -> None:
        # Yan menü yalnızca yeterli genişliğe ulaştığında başlıkları göster (sıfır kırpılma)
        self.brand_title_lbl.setVisible(visible)
        self.brand_sub_lbl.setVisible(visible)
        self.sec_main_lbl.setText(gt("nav_sec_main") if visible else "")

    def _create_nav_button(self, key: str, label_key: str) -> QPushButton:
        btn = QPushButton()
        btn.setProperty("nav", True)
        btn.setProperty("label_key", label_key)
        btn.setCheckable(True)
        btn.setFixedHeight(40)
        btn.setIconSize(QSize(17, 17))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(lambda _checked=False, k=key: self.navigate_to(k))
        self.nav_group.addButton(btn)
        self._nav_buttons[key] = btn
        return btn

    def _update_nav_icons(self) -> None:
        for key, btn in self._nav_buttons.items():
            icon_name = self.NAV_ICONS.get(key, "book")
            color = TOKENS["accent"] if key == self._current_key else TOKENS["muted"]
            btn.setIcon(fa_icon(icon_name, color=color, size=17))

    def _sync_gliding_bar(self) -> None:
        btn = self._nav_buttons.get(self._current_key)
        if btn is not None:
            self.gliding_bar.move_to_button(btn)

    def _register_pages(self) -> None:
        self._add_page(
            "dashboard",
            DashboardTab(
                navigate_cb=self.navigate_to,
                global_refresh_cb=self.refresh_all_pages,
            ),
        )
        self._add_page("books", BooksTab(global_refresh_cb=self.refresh_all_pages, can_delete=True))
        self._add_page("members", MembersTab(global_refresh_cb=self.refresh_all_pages, can_delete=True))
        self._add_page("loans", LoansTab(global_refresh_cb=self.refresh_all_pages))
        self._add_page(
            "res_fines",
            ReservationsFinesTab(global_refresh_cb=self.refresh_all_pages, is_manager=False),
        )

    def _add_page(self, key: str, widget: QWidget) -> None:
        self._pages[key] = widget
        self.stack.addWidget(widget)

    def navigate_to(self, key: str, animate: bool = True) -> None:
        if key not in self._pages:
            return
        self._current_key = key
        btn = self._nav_buttons.get(key)
        if btn is not None:
            btn.setChecked(True)
            self.page_title_lbl.setText(gt(btn.property("label_key")))
            self.gliding_bar.move_to_button(btn)
        self._update_nav_icons()

        page = self._pages[key]
        if hasattr(page, "refresh_data"):
            page.refresh_data()
        self.stack.setCurrentWidget(page)
        self.sidebar.raise_()
        if animate:
            fade_in_widget(page, duration_ms=210)

    def refresh_all_pages(self) -> None:
        for page in self._pages.values():
            if hasattr(page, "refresh_data"):
                page.refresh_data()

    def retranslate_ui(self) -> None:
        self.setWindowTitle(gt("window_title"))
        self.brand_title_lbl.setText(gt("brand_title"))
        self.brand_sub_lbl.setText(gt("brand_sub"))
        self._on_sidebar_labels_changed(self.sidebar.labels_visible)

        for key, btn in self._nav_buttons.items():
            lbl_text = gt(btn.property("label_key"))
            btn.setToolTip(lbl_text)
            btn.setText(f"   {btn_label(lbl_text)}")
            if key == self._current_key:
                self.page_title_lbl.setText(lbl_text)

        self.btn_switch_role.setToolTip(gt("btn_switch_role"))
        self.btn_switch_role.setText(f"   {gt('btn_switch_role')}")

        self._update_nav_icons()

        self.role_badge_lbl.setText(gt("role_admin"))
        self.db_badge_lbl.setText(
            gt("db_badge", db=self.db_info.get("db_name", "library.db"))
        )
        self.btn_lang.setText(f" {gt('btn_lang')}")
        self.status_bar.showMessage(
            gt("statusbar_ready", db=self.db_info.get("db_name", "library.db"))
        )

        for page in self._pages.values():
            if hasattr(page, "retranslate_ui"):
                page.retranslate_ui()

    def _on_toggle_lang(self) -> None:
        toggle_lang()
        self.retranslate_ui()

    def _on_switch_role(self) -> None:
        self.switch_role_requested = True
        self.close()
