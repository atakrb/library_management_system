# Ana masaüstü penceresi, açılır-kapanır animasyonlu yan menü ve klavye kısayolları

from PySide6.QtCore import QEasingCurve, QSize, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QKeySequence, QShortcut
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

from src.database import DatabaseError, initialize_database
from src.gui.animations import GlidingSidebarBar, fade_in_widget
from src.gui.books_tab import BooksTab
from src.gui.dashboard_tab import DashboardTab
from src.gui.i18n import gt, toggle_lang
from src.gui.icons import fa_icon, fa_pixmap
from src.gui.loans_tab import LoansTab
from src.gui.members_tab import MembersTab
from src.gui.reports_tab import ReportsTab
from src.gui.res_fines_tab import ReservationsFinesTab
from src.gui.staff_tab import StaffTab
from src.gui.theme import ask_confirm, btn_label, show_error, show_info


class MainWindow(QMainWindow):
    # Kütüphane Yönetim Sistemi ana masaüstü penceresi

    SIDEBAR_EXPANDED_W = 240
    SIDEBAR_COLLAPSED_W = 68

    NAV_ICONS: dict[str, str] = {
        "dashboard": "gauge-high",
        "books": "book-open",
        "members": "users",
        "loans": "right-left",
        "res_fines": "bookmark",
        "reports": "chart-column",
        "staff": "user-shield",
    }

    def __init__(self, role: str, db_info: dict) -> None:
        super().__init__()
        self.role = role
        self.db_info = db_info
        self.switch_role_requested = False
        self.sidebar_collapsed = False
        self._sidebar_anim: QVariantAnimation | None = None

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

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        outer = QHBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # 1. Açılır-Kapanır Animasyonlu Sol Menü
        self.sidebar = QFrame()
        self.sidebar.setObjectName("Sidebar")
        self.sidebar.setFixedWidth(self.SIDEBAR_EXPANDED_W)
        self._sb_layout = QVBoxLayout(self.sidebar)
        self._sb_layout.setContentsMargins(14, 18, 12, 16)
        self._sb_layout.setSpacing(5)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(9)
        self.emblem = QLabel()
        self.emblem.setFixedSize(34, 34)
        self.emblem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.emblem.setStyleSheet(
            "background-color: #2A231E; border: 1px solid #453A32; border-radius: 8px;"
        )
        self.emblem.setPixmap(fa_pixmap("landmark", color="#C89B53", size=16))

        brand_col = QVBoxLayout()
        brand_col.setSpacing(1)
        self.brand_title_lbl = QLabel()
        self.brand_title_lbl.setObjectName("BrandTitle")
        self.brand_sub_lbl = QLabel()
        self.brand_sub_lbl.setObjectName("BrandSub")
        brand_col.addWidget(self.brand_title_lbl)
        brand_col.addWidget(self.brand_sub_lbl)

        self.btn_toggle_sidebar = QPushButton()
        self.btn_toggle_sidebar.setObjectName("SidebarToggleBtn")
        self.btn_toggle_sidebar.setFixedSize(34, 34)
        self.btn_toggle_sidebar.setIconSize(QSize(14, 14))
        self.btn_toggle_sidebar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle_sidebar.clicked.connect(lambda: self.toggle_sidebar(animate=True))

        brand_row.addWidget(self.emblem)
        brand_row.addLayout(brand_col, 1)
        brand_row.addWidget(self.btn_toggle_sidebar)
        self._sb_layout.addLayout(brand_row)
        self._sb_layout.addSpacing(12)

        self.sec_main_lbl = QLabel()
        self.sec_main_lbl.setObjectName("NavSection")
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

        self._sb_layout.addSpacing(8)
        self.sec_analytics_lbl = QLabel()
        self.sec_analytics_lbl.setObjectName("NavSection")
        self._sb_layout.addWidget(self.sec_analytics_lbl)

        self._sb_layout.addWidget(self._create_nav_button("reports", "nav_reports"))
        if self.role == "manager":
            self._sb_layout.addWidget(self._create_nav_button("staff", "nav_staff"))

        self._sb_layout.addStretch()

        self.btn_reset_db = QPushButton()
        self.btn_reset_db.setObjectName("SidebarUtilBtn")
        self.btn_reset_db.setIcon(fa_icon("rotate-left", "#C89B53", 14))
        self.btn_reset_db.setIconSize(QSize(15, 15))
        self.btn_reset_db.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_reset_db.clicked.connect(self._on_reset_database)
        self._sb_layout.addWidget(self.btn_reset_db)

        self.btn_switch_role = QPushButton()
        self.btn_switch_role.setObjectName("SidebarUtilBtn")
        self.btn_switch_role.setIcon(fa_icon("arrow-right-from-bracket", "#DFD7CB", 14))
        self.btn_switch_role.setIconSize(QSize(15, 15))
        self.btn_switch_role.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_switch_role.clicked.connect(self._on_switch_role)
        self._sb_layout.addWidget(self.btn_switch_role)

        # Aktif sekmeyi takip eden animasyonlu gösterge çubuğu
        self.gliding_bar = GlidingSidebarBar(self.sidebar)

        outer.addWidget(self.sidebar)

        # 2. Sağ İçerik Alanı (TopBar + QStackedWidget)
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
        self.role_badge_lbl.setObjectName(
            "RoleBadgeManager" if self.role == "manager" else "RoleBadgeAdmin"
        )

        self.db_badge_lbl = QLabel()
        self.db_badge_lbl.setFixedHeight(28)
        self.db_badge_lbl.setObjectName("DbBadge")

        self.btn_lang = QPushButton()
        self.btn_lang.setIcon(fa_icon("globe", "#3D3630", 13))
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

        # 3. Alt Durum Çubuğu (QStatusBar)
        self.status_bar = QStatusBar(self)
        self.status_bar.setSizeGripEnabled(True)
        self.setStatusBar(self.status_bar)

    def _bind_shortcuts(self) -> None:
        # Klavye kısayolları: Ctrl+B (Yan Menü), F5 (Yenile), Ctrl+L (Dil), Ctrl+1..7 (Sekme Geçişi)
        QShortcut(QKeySequence("Ctrl+B"), self).activated.connect(
            lambda: self.toggle_sidebar(animate=True)
        )
        QShortcut(QKeySequence("F5"), self).activated.connect(self.refresh_all_pages)
        QShortcut(QKeySequence("Ctrl+L"), self).activated.connect(self._on_toggle_lang)
        ordered_keys = ["dashboard", "books", "members", "loans", "res_fines", "reports"]
        if self.role == "manager":
            ordered_keys.append("staff")
        for idx, key in enumerate(ordered_keys, start=1):
            QShortcut(QKeySequence(f"Ctrl+{idx}"), self).activated.connect(
                lambda k=key: self.navigate_to(k)
            )

    def toggle_sidebar(self, animate: bool = True) -> None:
        # Sol menüyü QVariantAnimation ile yumuşak şekilde daralt veya genişlet
        self.sidebar_collapsed = not self.sidebar_collapsed
        target_w = (
            self.SIDEBAR_COLLAPSED_W if self.sidebar_collapsed else self.SIDEBAR_EXPANDED_W
        )

        if self._sidebar_anim is not None:
            self._sidebar_anim.stop()

        if self.sidebar_collapsed:
            self._apply_sidebar_mode_content(collapsed=True)

        if not animate:
            self.sidebar.setFixedWidth(target_w)
            self._apply_sidebar_mode_content(collapsed=self.sidebar_collapsed)
            self._sync_gliding_bar()
            return

        anim = QVariantAnimation(self)
        anim.setDuration(220)
        anim.setStartValue(self.sidebar.width())
        anim.setEndValue(target_w)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        def _on_step(val: object) -> None:
            w = int(val)
            self.sidebar.setFixedWidth(w)
            if not self.sidebar_collapsed and w >= self.SIDEBAR_EXPANDED_W - 24:
                self._apply_sidebar_mode_content(collapsed=False)
            self._sync_gliding_bar()

        def _on_finished() -> None:
            self.sidebar.setFixedWidth(target_w)
            self._apply_sidebar_mode_content(collapsed=self.sidebar_collapsed)
            self._sync_gliding_bar()

        anim.valueChanged.connect(_on_step)
        anim.finished.connect(_on_finished)
        self._sidebar_anim = anim
        anim.start()

    def _apply_sidebar_mode_content(self, collapsed: bool) -> None:
        self.emblem.setVisible(not collapsed)
        self.brand_title_lbl.setVisible(not collapsed)
        self.brand_sub_lbl.setVisible(not collapsed)
        self.sec_main_lbl.setVisible(not collapsed)
        self.sec_analytics_lbl.setVisible(not collapsed)

        if collapsed:
            self._sb_layout.setContentsMargins(10, 18, 10, 16)
            self.btn_toggle_sidebar.setIcon(fa_icon("bars", "#C89B53", 15))
            self.btn_toggle_sidebar.setToolTip(gt("btn_toggle_sb_expand"))
        else:
            self._sb_layout.setContentsMargins(14, 18, 12, 16)
            self.btn_toggle_sidebar.setIcon(fa_icon("angles-left", "#DFD7CB", 14))
            self.btn_toggle_sidebar.setToolTip(gt("btn_toggle_sb_collapse"))

        for btn in self._nav_buttons.values():
            lbl_text = gt(btn.property("label_key"))
            btn.setToolTip(lbl_text)
            btn.setProperty("collapsed", collapsed)
            btn.setText("" if collapsed else f"  {btn_label(lbl_text)}")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        for util_btn, key in (
            (self.btn_reset_db, "btn_reset_db"),
            (self.btn_switch_role, "btn_switch_role"),
        ):
            txt = gt(key)
            util_btn.setToolTip(txt)
            util_btn.setProperty("collapsed", collapsed)
            util_btn.setText("" if collapsed else f"  {txt}")
            util_btn.style().unpolish(util_btn)
            util_btn.style().polish(util_btn)

    def _create_nav_button(self, key: str, label_key: str) -> QPushButton:
        btn = QPushButton()
        btn.setProperty("nav", True)
        btn.setProperty("collapsed", False)
        btn.setProperty("label_key", label_key)
        btn.setCheckable(True)
        btn.setIconSize(QSize(16, 16))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(lambda _checked=False, k=key: self.navigate_to(k))
        self.nav_group.addButton(btn)
        self._nav_buttons[key] = btn
        return btn

    def _update_nav_icons(self) -> None:
        for key, btn in self._nav_buttons.items():
            icon_name = self.NAV_ICONS.get(key, "book")
            color = "#C89B53" if key == self._current_key else "#A99E90"
            btn.setIcon(fa_icon(icon_name, color=color, size=16))

    def _sync_gliding_bar(self) -> None:
        btn = self._nav_buttons.get(self._current_key)
        if btn is not None:
            self.gliding_bar.move_to_button(btn)

    def _register_pages(self) -> None:
        self._add_page(
            "dashboard",
            DashboardTab(
                role=self.role,
                navigate_cb=self.navigate_to,
                global_refresh_cb=self.refresh_all_pages,
            ),
        )
        self._add_page("books", BooksTab(global_refresh_cb=self.refresh_all_pages))
        self._add_page("members", MembersTab(global_refresh_cb=self.refresh_all_pages))
        self._add_page("loans", LoansTab(global_refresh_cb=self.refresh_all_pages))
        self._add_page(
            "res_fines",
            ReservationsFinesTab(global_refresh_cb=self.refresh_all_pages),
        )
        self._add_page("reports", ReportsTab())
        if self.role == "manager":
            self._add_page("staff", StaffTab(global_refresh_cb=self.refresh_all_pages))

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
        if animate:
            fade_in_widget(page, duration_ms=190)

    def refresh_all_pages(self) -> None:
        for page in self._pages.values():
            if hasattr(page, "refresh_data"):
                page.refresh_data()

    def retranslate_ui(self) -> None:
        self.setWindowTitle(gt("window_title"))
        self.brand_title_lbl.setText(gt("brand_title"))
        self.brand_sub_lbl.setText(gt("brand_sub"))
        self.sec_main_lbl.setText(gt("nav_sec_main"))
        self.sec_analytics_lbl.setText(gt("nav_sec_analytics"))

        cur_btn = self._nav_buttons.get(self._current_key)
        if cur_btn is not None:
            self.page_title_lbl.setText(gt(cur_btn.property("label_key")))

        self._update_nav_icons()
        self._apply_sidebar_mode_content(collapsed=self.sidebar_collapsed)

        self.role_badge_lbl.setText(
            gt("role_manager") if self.role == "manager" else gt("role_admin")
        )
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

    def _on_reset_database(self) -> None:
        if not ask_confirm(self, gt("confirm_reset_t"), gt("confirm_reset_m")):
            return
        try:
            self.db_info = initialize_database(force_reset=True)
            self.retranslate_ui()
            self.refresh_all_pages()
            show_info(
                self,
                gt("reset_done_t"),
                gt("reset_done_m", db=self.db_info["db_name"]),
            )
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))

    def _on_switch_role(self) -> None:
        self.switch_role_requested = True
        self.close()
