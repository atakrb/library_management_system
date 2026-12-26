# Yönetici (manager) rolüne özel ayrı Yönetici Portalı penceresi ve yürütme özeti ekranı

from typing import Callable

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QFont, QKeySequence, QResizeEvent, QShortcut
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

from src import queries
from src.database import DatabaseError, initialize_database
from src.gui.animations import GlidingSidebarBar, HoverSidebar, fade_in_widget
from src.gui.i18n import gt, gval, toggle_lang
from src.gui.icons import fa_icon, fa_pixmap, serif_font
from src.gui.reports_tab import ReportsTab
from src.gui.res_fines_tab import ReservationsFinesTab
from src.gui.staff_tab import StaffTab
from src.gui.theme import (
    TOKENS,
    KpiCard,
    ask_confirm,
    btn_label,
    make_item,
    make_table,
    show_error,
    show_info,
)


class ManagerDashboardTab(QWidget):
    # Yönetici portalına özel performans özeti, personel iş yükü ve üyelik ceza tabloları

    def __init__(
        self,
        navigate_cb: Callable[[str], None],
        reset_db_cb: Callable[[], None],
        global_refresh_cb: Callable[[], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.navigate_cb = navigate_cb
        self.reset_db_cb = reset_db_cb
        self.global_refresh_cb = global_refresh_cb
        self._build_ui()
        self.retranslate_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(15)

        header_row = QHBoxLayout()
        t_col = QVBoxLayout()
        t_col.setSpacing(2)
        self.title_lbl = QLabel()
        self.title_lbl.setFont(serif_font(20, QFont.Weight.Bold))
        self.sub_lbl = QLabel()
        self.sub_lbl.setObjectName("MutedText")
        t_col.addWidget(self.title_lbl)
        t_col.addWidget(self.sub_lbl)

        header_row.addLayout(t_col, 1)

        self.btn_sync = QPushButton()
        self.btn_sync.setObjectName("WarnBtn")
        self.btn_sync.setIcon(fa_icon("bolt", "#FFFFFF", 13))
        self.btn_sync.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_sync.clicked.connect(self._on_auto_sync)

        self.btn_refresh = QPushButton()
        self.btn_refresh.setIcon(fa_icon("arrows-rotate", TOKENS["accent"], 13))
        self.btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh.clicked.connect(self.global_refresh_cb)

        header_row.addWidget(self.btn_sync)
        header_row.addWidget(self.btn_refresh)
        root.addLayout(header_row)

        # Yönetici KPI Kartları
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)
        self.card_staff = KpiCard("user-shield", accent_hex="#5B4431", badge_bg="#F5EFE6")
        self.card_loans = KpiCard("right-left", accent_hex="#B08247", badge_bg="#F8F1E4")
        self.card_fines = KpiCard("coins", accent_hex="#B34B3E", badge_bg="#F9ECEA")
        self.card_util = KpiCard("chart-column", accent_hex="#447454", badge_bg="#EEF4F0")
        for c in (self.card_staff, self.card_loans, self.card_fines, self.card_util):
            kpi_row.addWidget(c, 1)
        root.addLayout(kpi_row)

        # Yönetici Hızlı Erişim Butonları
        qa_row = QHBoxLayout()
        qa_row.setSpacing(10)

        self.btn_qa_staff = QPushButton()
        self.btn_qa_staff.setObjectName("PrimaryBtn")
        self.btn_qa_staff.setIcon(fa_icon("user-tie", "#FFFFFF", 13))
        self.btn_qa_staff.clicked.connect(lambda: self.navigate_cb("staff"))

        self.btn_qa_reports = QPushButton()
        self.btn_qa_reports.setObjectName("SuccessBtn")
        self.btn_qa_reports.setIcon(fa_icon("chart-bar", "#FFFFFF", 13))
        self.btn_qa_reports.clicked.connect(lambda: self.navigate_cb("reports"))

        self.btn_qa_fines = QPushButton()
        self.btn_qa_fines.setIcon(fa_icon("hand-holding-dollar", TOKENS["accent"], 13))
        self.btn_qa_fines.clicked.connect(lambda: self.navigate_cb("oversight"))

        self.btn_qa_reset = QPushButton()
        self.btn_qa_reset.setIcon(fa_icon("rotate-left", TOKENS["amber"], 13))
        self.btn_qa_reset.clicked.connect(self.reset_db_cb)

        for b in (self.btn_qa_staff, self.btn_qa_reports, self.btn_qa_fines, self.btn_qa_reset):
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setIconSize(QSize(14, 14))
            qa_row.addWidget(b)
        qa_row.addStretch()
        root.addLayout(qa_row)

        # İki Yönetici Özet Tablosu (Personel İş Yükü + Üyelik & Ceza Dağılımı)
        tables_row = QHBoxLayout()
        tables_row.setSpacing(14)

        staff_card = QFrame()
        staff_card.setObjectName("Card")
        s_lay = QVBoxLayout(staff_card)
        s_lay.setContentsMargins(14, 12, 14, 14)
        s_lay.setSpacing(8)
        s_hdr = QHBoxLayout()
        s_ic = QLabel()
        s_ic.setPixmap(fa_pixmap("user-shield", color=TOKENS["accent"], size=15))
        self.workload_title_lbl = QLabel()
        self.workload_title_lbl.setObjectName("SectionTitle")
        s_hdr.addWidget(s_ic)
        s_hdr.addWidget(self.workload_title_lbl)
        s_hdr.addStretch()
        self.workload_table = make_table(5, stretch_cols=(0, 1))
        s_lay.addLayout(s_hdr)
        s_lay.addWidget(self.workload_table, 1)

        tier_card = QFrame()
        tier_card.setObjectName("Card")
        t_lay = QVBoxLayout(tier_card)
        t_lay.setContentsMargins(14, 12, 14, 14)
        t_lay.setSpacing(8)
        t_hdr = QHBoxLayout()
        t_ic = QLabel()
        t_ic.setPixmap(fa_pixmap("chart-pie", color=TOKENS["amber"], size=15))
        self.tier_title_lbl = QLabel()
        self.tier_title_lbl.setObjectName("SectionTitle")
        t_hdr.addWidget(t_ic)
        t_hdr.addWidget(self.tier_title_lbl)
        t_hdr.addStretch()
        self.tier_table = make_table(5, stretch_cols=(0, 1, 2, 3, 4))
        t_lay.addLayout(t_hdr)
        t_lay.addWidget(self.tier_table, 1)

        tables_row.addWidget(staff_card, 1)
        tables_row.addWidget(tier_card, 1)
        root.addLayout(tables_row, 1)

    def retranslate_ui(self) -> None:
        self.title_lbl.setText(gt("mgr_dash_title"))
        self.sub_lbl.setText(gt("mgr_dash_sub"))
        self.btn_sync.setText(btn_label(gt("qa_autosync")))
        self.btn_refresh.setText(btn_label(gt("btn_refresh")))

        self.btn_qa_staff.setText(btn_label(gt("mgr_qa_staff")))
        self.btn_qa_reports.setText(btn_label(gt("mgr_qa_reports")))
        self.btn_qa_fines.setText(btn_label(gt("mgr_qa_fines")))
        self.btn_qa_reset.setText(btn_label(gt("mgr_qa_reset")))

        self.workload_title_lbl.setText(gt("mgr_tbl_workload"))
        self.workload_table.setHorizontalHeaderLabels(
            [gt("col_name"), gt("col_role"), gt("rs_processed"), gt("rs_overdue"), gt("rs_fines")]
        )

        self.tier_title_lbl.setText(gt("mgr_tbl_tiers"))
        self.tier_table.setHorizontalHeaderLabels(
            [gt("col_tier"), gt("rt_members"), gt("rt_loans"), gt("rt_total_fines"), gt("rt_unpaid_fines")]
        )
        self.refresh_data()

    def refresh_data(self) -> None:
        try:
            d_stats = queries.get_dashboard_stats()
            m_stats = queries.get_manager_stats()
            tier_rows = queries.get_membership_tier_report()
            staff_rows = queries.get_staff_workload_report()

            total_assessed = sum(float(r["total_fines"]) for r in tier_rows)
            total_copies = max(1, int(d_stats["total_copies"]))
            borrowed_copies = total_copies - int(d_stats["available_copies"])
            util_pct = round((borrowed_copies / total_copies) * 100.0, 1)

            self.card_staff.set_content(
                gt("mgr_kpi_staff"),
                float(m_stats["total_staff"]),
                gt("mgr_kpi_staff_s", roles=m_stats["active_roles"]),
            )
            self.card_loans.set_content(
                gt("mgr_kpi_loans"),
                float(m_stats["total_loans_handled"]),
                gt("mgr_kpi_loans_s", active=d_stats["active_loans"], ovd=d_stats["overdue_loans"]),
            )
            self.card_fines.set_content(
                gt("mgr_kpi_fines"),
                float(d_stats["unpaid_fines"]),
                gt("mgr_kpi_fines_s", total=total_assessed),
                is_currency=True,
            )
            self.card_util.title_lbl.setText(gt("mgr_kpi_util"))
            self.card_util.value_lbl.setText(f"{util_pct:.1f}%")
            self.card_util.sub_lbl.setText(
                gt("mgr_kpi_util_s", avail=d_stats["available_copies"], total=d_stats["total_copies"])
            )

            self.workload_table.setSortingEnabled(False)
            self.workload_table.setRowCount(len(staff_rows))
            for idx, r in enumerate(staff_rows):
                self.workload_table.setItem(idx, 0, make_item(r["staff_name"], bold=True, serif=True))
                self.workload_table.setItem(idx, 1, make_item(gval(r["role"])))
                self.workload_table.setItem(
                    idx, 2, make_item(str(r["loans_processed"]), Qt.AlignmentFlag.AlignCenter, bold=True, color_hex=TOKENS["accent"], user_data=int(r["loans_processed"]))
                )
                ovd = int(r["overdue_loans"] or 0)
                self.workload_table.setItem(
                    idx, 3, make_item(str(ovd), Qt.AlignmentFlag.AlignCenter, bold=(ovd > 0), color_hex=TOKENS["terracotta"] if ovd > 0 else None, user_data=ovd)
                )
                self.workload_table.setItem(
                    idx, 4, make_item(f"${float(r['related_fines']):.2f}", Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, user_data=float(r["related_fines"]))
                )
            self.workload_table.setSortingEnabled(True)

            self.tier_table.setSortingEnabled(False)
            self.tier_table.setRowCount(len(tier_rows))
            for idx, r in enumerate(tier_rows):
                self.tier_table.setItem(idx, 0, make_item(gval(r["membership_tier"]), bold=True, serif=True))
                self.tier_table.setItem(idx, 1, make_item(str(r["member_count"]), Qt.AlignmentFlag.AlignCenter, user_data=int(r["member_count"])))
                self.tier_table.setItem(idx, 2, make_item(str(r["total_loans"]), Qt.AlignmentFlag.AlignCenter, bold=True, user_data=int(r["total_loans"])))
                self.tier_table.setItem(idx, 3, make_item(f"${float(r['total_fines']):.2f}", Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, user_data=float(r["total_fines"])))
                unp = float(r["unpaid_fines"])
                self.tier_table.setItem(idx, 4, make_item(f"${unp:.2f}", Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, bold=(unp > 0), color_hex=TOKENS["terracotta"] if unp > 0 else TOKENS["sage"], user_data=unp))
            self.tier_table.setSortingEnabled(True)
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


class ManagerWindow(QMainWindow):
    # Yönetici (manager) rolüne özel ayrı masaüstü portal penceresi

    SIDEBAR_EXPANDED_W = 244
    SIDEBAR_COLLAPSED_W = 72

    NAV_ICONS: dict[str, str] = {
        "mgr_overview": "gauge-high",
        "staff": "user-shield",
        "reports": "chart-column",
        "oversight": "bookmark",
    }

    def __init__(self, db_info: dict) -> None:
        super().__init__()
        self.role = "manager"
        self.db_info = db_info
        self.switch_role_requested = False

        self.setMinimumSize(1160, 740)
        self.resize(1320, 820)

        self._nav_buttons: dict[str, QPushButton] = {}
        self._pages: dict[str, QWidget] = {}
        self._current_key = "mgr_overview"

        self._build_ui()
        self._bind_shortcuts()
        self.retranslate_ui()
        self.navigate_to("mgr_overview", animate=False)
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

        self._rail_spacer = QWidget()
        self._rail_spacer.setFixedWidth(self.SIDEBAR_COLLAPSED_W)
        outer.addWidget(self._rail_spacer)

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
        self.role_badge_lbl.setObjectName("RoleBadgeManager")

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

        # Aynı tema dilinde overlay HoverSidebar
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
            "background-color: #F7EFE0; border: 1px solid #E4CFAF; border-radius: 10px;"
        )
        self.emblem.setPixmap(fa_pixmap("shield-halved", color="#8C622B", size=20))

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

        self.sec_exec_lbl = QLabel()
        self.sec_exec_lbl.setObjectName("NavSection")
        self.sec_exec_lbl.setFixedHeight(22)
        self._sb_layout.addWidget(self.sec_exec_lbl)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)

        for key, lbl_key in (
            ("mgr_overview", "nav_mgr_overview"),
            ("staff", "nav_staff"),
            ("reports", "nav_reports"),
            ("oversight", "nav_mgr_oversight"),
        ):
            self._sb_layout.addWidget(self._create_nav_button(key, lbl_key))

        self._sb_layout.addStretch()

        self.btn_reset_db = QPushButton()
        self.btn_reset_db.setObjectName("SidebarUtilBtn")
        self.btn_reset_db.setFixedHeight(38)
        self.btn_reset_db.setIcon(fa_icon("rotate-left", TOKENS["amber"], 16))
        self.btn_reset_db.setIconSize(QSize(16, 16))
        self.btn_reset_db.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_reset_db.clicked.connect(self._on_reset_database)
        self._sb_layout.addWidget(self.btn_reset_db)

        self.btn_switch_role = QPushButton()
        self.btn_switch_role.setObjectName("SidebarUtilBtn")
        self.btn_switch_role.setFixedHeight(38)
        self.btn_switch_role.setIcon(fa_icon("arrow-right-from-bracket", TOKENS["muted"], 16))
        self.btn_switch_role.setIconSize(QSize(16, 16))
        self.btn_switch_role.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_switch_role.clicked.connect(self._on_switch_role)
        self._sb_layout.addWidget(self.btn_switch_role)

        self.gliding_bar = GlidingSidebarBar(self.sidebar)
        self.sidebar.raise_()

        self.status_bar = QStatusBar(self)
        self.status_bar.setSizeGripEnabled(True)
        self.setStatusBar(self.status_bar)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.sidebar.setFixedHeight(self._central.height())
        self.sidebar.raise_()

    def _bind_shortcuts(self) -> None:
        QShortcut(QKeySequence("Ctrl+B"), self).activated.connect(
            lambda: self.toggle_sidebar(animate=True)
        )
        QShortcut(QKeySequence("F5"), self).activated.connect(self.refresh_all_pages)
        QShortcut(QKeySequence("Ctrl+L"), self).activated.connect(self._on_toggle_lang)
        for idx, key in enumerate(("mgr_overview", "staff", "reports", "oversight"), start=1):
            QShortcut(QKeySequence(f"Ctrl+{idx}"), self).activated.connect(
                lambda k=key: self.navigate_to(k)
            )

    def toggle_sidebar(self, animate: bool = True) -> None:
        self.sidebar.set_pinned(not self.sidebar.is_expanded, animate=animate)

    def _on_sidebar_labels_changed(self, visible: bool) -> None:
        self.brand_title_lbl.setVisible(visible)
        self.brand_sub_lbl.setVisible(visible)
        self.sec_exec_lbl.setText(gt("nav_sec_exec") if visible else "")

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
            "mgr_overview",
            ManagerDashboardTab(
                navigate_cb=self.navigate_to,
                reset_db_cb=self._on_reset_database,
                global_refresh_cb=self.refresh_all_pages,
            ),
        )
        self._add_page("staff", StaffTab(global_refresh_cb=self.refresh_all_pages))
        self._add_page("reports", ReportsTab())
        self._add_page(
            "oversight",
            ReservationsFinesTab(global_refresh_cb=self.refresh_all_pages, is_manager=True),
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
        self.setWindowTitle(gt("mgr_win_title"))
        self.brand_title_lbl.setText(gt("brand_title"))
        self.brand_sub_lbl.setText(gt("mgr_brand_sub"))
        self._on_sidebar_labels_changed(self.sidebar.labels_visible)

        for key, btn in self._nav_buttons.items():
            lbl_text = gt(btn.property("label_key"))
            btn.setToolTip(lbl_text)
            btn.setText(f"   {btn_label(lbl_text)}")
            if key == self._current_key:
                self.page_title_lbl.setText(lbl_text)

        self.btn_reset_db.setToolTip(gt("btn_reset_db"))
        self.btn_reset_db.setText(f"   {gt('btn_reset_db')}")
        self.btn_switch_role.setToolTip(gt("btn_switch_role"))
        self.btn_switch_role.setText(f"   {gt('btn_switch_role')}")

        self._update_nav_icons()
        self.role_badge_lbl.setText(gt("role_manager"))
        self.db_badge_lbl.setText(gt("db_badge", db=self.db_info.get("db_name", "library.db")))
        self.btn_lang.setText(f" {gt('btn_lang')}")
        self.status_bar.showMessage(gt("statusbar_ready", db=self.db_info.get("db_name", "library.db")))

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
            show_info(self, gt("reset_done_t"), gt("reset_done_m", db=self.db_info["db_name"]))
        except DatabaseError as err:
            show_error(self, gt("err_db_title"), str(err))

    def _on_switch_role(self) -> None:
        self.switch_role_requested = True
        self.close()
