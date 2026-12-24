# GROUP BY özet raporları, QtCharts grafikleri, SQL görüntüleyici ve PDF/CSV dışa aktarma

import csv
import html
import re
from pathlib import Path

from PySide6.QtCharts import (
    QBarCategoryAxis,
    QBarSeries,
    QBarSet,
    QChart,
    QChartView,
    QHorizontalBarSeries,
    QPieSeries,
    QValueAxis,
)
from PySide6.QtCore import QMargins, QSize, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QPainter,
    QPageLayout,
    QPageSize,
    QPdfWriter,
    QSyntaxHighlighter,
    QTextCharFormat,
    QTextDocument,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from src import queries
from src.database import DatabaseError
from src.gui.i18n import gt, gval
from src.gui.icons import fa_icon, sans_font, serif_font
from src.gui.theme import (
    KpiCard,
    btn_label,
    make_item,
    make_table,
    show_error,
    show_info,
)

ARCHIVAL_CHART_COLORS = ("#214234", "#B07D32", "#8E2F24", "#5A4634", "#3B6E52", "#7A631D")


class SqlHighlighter(QSyntaxHighlighter):
    # Canlı gösterilen GROUP BY / JOIN SQL sorguları için özel sözdizimi renklendiricisi

    KEYWORDS = (
        "SELECT",
        "FROM",
        "LEFT",
        "INNER",
        "JOIN",
        "ON",
        "WHERE",
        "GROUP",
        "BY",
        "ORDER",
        "DESC",
        "ASC",
        "AS",
        "CASE",
        "WHEN",
        "THEN",
        "ELSE",
        "END",
        "LIMIT",
        "AND",
        "OR",
    )
    FUNCTIONS = ("COUNT", "SUM", "AVG", "ROUND", "COALESCE", "DISTINCT", "MAX", "MIN")

    def __init__(self, parent) -> None:
        super().__init__(parent)
        self.kw_fmt = QTextCharFormat()
        self.kw_fmt.setForeground(QColor("#214234"))
        self.kw_fmt.setFontWeight(QFont.Weight.Bold)

        self.fn_fmt = QTextCharFormat()
        self.fn_fmt.setForeground(QColor("#9E6B25"))
        self.fn_fmt.setFontWeight(QFont.Weight.Bold)

        self.str_fmt = QTextCharFormat()
        self.str_fmt.setForeground(QColor("#8E2F24"))

    def highlightBlock(self, text: str) -> None:
        for kw in self.KEYWORDS:
            for match in re.finditer(rf"\b{kw}\b", text, re.IGNORECASE):
                self.setFormat(match.start(), match.end() - match.start(), self.kw_fmt)
        for fn in self.FUNCTIONS:
            for match in re.finditer(rf"\b{fn}\b", text, re.IGNORECASE):
                self.setFormat(match.start(), match.end() - match.start(), self.fn_fmt)
        for match in re.finditer(r"'[^']*'", text):
            self.setFormat(match.start(), match.end() - match.start(), self.str_fmt)


class ReportsTab(QWidget):
    # Çoklu JOIN ve GROUP BY analitik raporlar sekmesi

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._current_mode = 0
        self._animate_charts = True
        self._current_headers: list[str] = []
        self._current_export_rows: list[list[str]] = []
        self._build_ui()
        self.retranslate_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(13)

        # Üst Başlık + SQL Göster + PDF / CSV Dışa Aktarma
        header_row = QHBoxLayout()
        t_col = QVBoxLayout()
        t_col.setSpacing(2)
        self.heading_lbl = QLabel()
        self.heading_lbl.setFont(serif_font(19, QFont.Weight.Bold))
        self.sub_lbl = QLabel()
        self.sub_lbl.setObjectName("MutedText")
        t_col.addWidget(self.heading_lbl)
        t_col.addWidget(self.sub_lbl)

        header_row.addLayout(t_col)
        header_row.addStretch()

        self.btn_sql = QPushButton()
        self.btn_sql.setCheckable(True)
        self.btn_sql.setIcon(fa_icon("code", "#214234", 13))
        self.btn_sql.setIconSize(QSize(14, 14))
        self.btn_sql.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_sql.toggled.connect(self._on_toggle_sql)

        self.btn_csv = QPushButton()
        self.btn_csv.setIcon(fa_icon("file-csv", "#214234", 13))
        self.btn_csv.setIconSize(QSize(14, 14))
        self.btn_csv.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_csv.clicked.connect(self._on_export_csv)

        self.btn_pdf = QPushButton()
        self.btn_pdf.setObjectName("PrimaryBtn")
        self.btn_pdf.setIcon(fa_icon("file-pdf", "#FAF7F0", 13))
        self.btn_pdf.setIconSize(QSize(14, 14))
        self.btn_pdf.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pdf.clicked.connect(self._on_export_pdf)

        header_row.addWidget(self.btn_sql)
        header_row.addWidget(self.btn_csv)
        header_row.addWidget(self.btn_pdf)
        root.addLayout(header_row)

        # 4 Özet Analitik KPI Kartı
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)
        self.kpi_cats = KpiCard("tags", accent_hex="#214234", badge_bg="#E8EFEA")
        self.kpi_volume = KpiCard("right-left", accent_hex="#9A661F", badge_bg="#F6ECDA")
        self.kpi_fines = KpiCard("coins", accent_hex="#8E2F24", badge_bg="#F5E6E4")
        self.kpi_avg = KpiCard("chart-bar", accent_hex="#5A4634", badge_bg="#EFE9DF")
        for c in (self.kpi_cats, self.kpi_volume, self.kpi_fines, self.kpi_avg):
            kpi_row.addWidget(c, 1)
        root.addLayout(kpi_row)

        # 4 GROUP BY Rapor Seçici Sekme Çubuğu + Top Books Limit SpinBox
        mode_row = QHBoxLayout()
        mode_row.setSpacing(8)
        self.mode_group = QButtonGroup(self)
        self.mode_group.setExclusive(True)

        self.btn_m_cat = QPushButton()
        self.btn_m_tier = QPushButton()
        self.btn_m_staff = QPushButton()
        self.btn_m_top = QPushButton()

        mode_defs = [
            (0, self.btn_m_cat, "chart-bar"),
            (1, self.btn_m_tier, "chart-pie"),
            (2, self.btn_m_staff, "user-tie"),
            (3, self.btn_m_top, "trophy"),
        ]
        for idx, btn, ic_name in mode_defs:
            btn.setCheckable(True)
            btn.setProperty("ic_name", ic_name)
            btn.setIconSize(QSize(14, 14))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _c=False, m=idx: self._switch_mode(m))
            self.mode_group.addButton(btn, idx)
            mode_row.addWidget(btn)

        self.btn_m_cat.setChecked(True)
        mode_row.addStretch()

        self.limit_lbl = QLabel()
        self.limit_lbl.setObjectName("FieldLabel")
        self.limit_spin = QSpinBox()
        self.limit_spin.setRange(3, 25)
        self.limit_spin.setValue(10)
        self.limit_spin.valueChanged.connect(lambda _v: self.refresh_data())
        mode_row.addWidget(self.limit_lbl)
        mode_row.addWidget(self.limit_spin)
        root.addLayout(mode_row)

        # QSplitter: Sol GROUP BY Tablosu + Sağ Animasyonlu QtCharts Grafiği
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)

        table_card = QFrame()
        table_card.setObjectName("Card")
        t_lay = QVBoxLayout(table_card)
        t_lay.setContentsMargins(12, 12, 12, 12)
        self.table = make_table(6, stretch_cols=(0,))
        t_lay.addWidget(self.table, 1)

        chart_card = QFrame()
        chart_card.setObjectName("Card")
        c_lay = QVBoxLayout(chart_card)
        c_lay.setContentsMargins(10, 10, 10, 10)
        self.chart = QChart()
        self.chart.setAnimationOptions(QChart.AnimationOption.SeriesAnimations)
        self.chart.setBackgroundVisible(False)
        self.chart.setMargins(QMargins(8, 8, 8, 8))
        self.chart_view = QChartView(self.chart)
        self.chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.chart_view.setStyleSheet("background: transparent; border: none;")
        c_lay.addWidget(self.chart_view, 1)

        self.main_splitter.addWidget(table_card)
        self.main_splitter.addWidget(chart_card)
        self.main_splitter.setStretchFactor(0, 11)
        self.main_splitter.setStretchFactor(1, 9)
        self.main_splitter.setSizes([610, 440])
        root.addWidget(self.main_splitter, 1)

        # Açılır/Kapanır Sözdizimi Vurgulu SQL Sorgu Kutusu
        self.sql_card = QFrame()
        self.sql_card.setObjectName("Card")
        self.sql_card.setFixedHeight(155)
        s_lay = QVBoxLayout(self.sql_card)
        s_lay.setContentsMargins(12, 8, 12, 10)
        self.sql_box = QPlainTextEdit()
        self.sql_box.setReadOnly(True)
        mono_font = QFont("Consolas")
        mono_font.setPointSize(10)
        self.sql_box.setFont(mono_font)
        self.sql_box.setStyleSheet(
            "background-color: #F7F3EA; border: 1px solid #DED6C8; padding: 6px;"
        )
        self._highlighter = SqlHighlighter(self.sql_box.document())
        s_lay.addWidget(self.sql_box)
        self.sql_card.setVisible(False)
        root.addWidget(self.sql_card)

        self._style_mode_buttons()

    def _style_mode_buttons(self) -> None:
        active_css = (
            "background-color: #214234; color: #FAF7F0; border: 1px solid #173025; "
            "padding: 8px 14px; border-radius: 7px; font-weight: 700;"
        )
        idle_css = (
            "background-color: #FCF9F4; color: #3D3630; border: 1px solid #CFC5B4; "
            "padding: 8px 14px; border-radius: 7px; font-weight: 600;"
        )
        for idx, btn in enumerate(
            (self.btn_m_cat, self.btn_m_tier, self.btn_m_staff, self.btn_m_top)
        ):
            is_sel = idx == self._current_mode
            btn.setStyleSheet(active_css if is_sel else idle_css)
            ic_name = btn.property("ic_name")
            btn.setIcon(fa_icon(ic_name, "#FAF7F0" if is_sel else "#214234", 13))

        is_top = self._current_mode == 3
        self.limit_lbl.setVisible(is_top)
        self.limit_spin.setVisible(is_top)

    def _switch_mode(self, mode: int) -> None:
        self._current_mode = mode
        self._style_mode_buttons()
        self.refresh_data()

    def _on_toggle_sql(self, checked: bool) -> None:
        self.sql_card.setVisible(checked)

    def retranslate_ui(self) -> None:
        self.heading_lbl.setText(gt("rep_heading"))
        self.sub_lbl.setText(gt("rep_sub"))
        self.btn_sql.setText(btn_label(gt("rep_toggle_sql")))
        self.btn_csv.setText(btn_label(gt("rep_export_csv")))
        self.btn_pdf.setText(btn_label(gt("rep_export_pdf")))

        self.btn_m_cat.setText(btn_label(gt("rep_cat_tab")))
        self.btn_m_tier.setText(btn_label(gt("rep_tier_tab")))
        self.btn_m_staff.setText(btn_label(gt("rep_staff_tab")))
        self.btn_m_top.setText(btn_label(gt("rep_top_tab")))
        self.limit_lbl.setText(gt("rep_top_limit"))

        self._style_mode_buttons()
        self.refresh_data()

    def refresh_data(self) -> None:
        try:
            cat_rows = queries.get_category_summary_report()
            tier_rows = queries.get_membership_tier_report()

            total_loans = sum(int(r["total_loans"]) for r in cat_rows)
            total_fines = sum(float(r["total_fines"]) for r in tier_rows)
            total_members = sum(int(r["member_count"]) for r in tier_rows) or 1
            avg_loans = total_loans / total_members

            self.kpi_cats.set_content(
                gt("rep_kpi_cats"),
                float(len(cat_rows)),
                gt("rep_kpi_cats_s"),
            )
            self.kpi_volume.set_content(
                gt("rep_kpi_util"),
                float(total_loans),
                gt("rep_kpi_util_s"),
            )
            self.kpi_fines.set_content(
                gt("rep_kpi_fines_total"),
                float(total_fines),
                gt("rep_kpi_fines_s"),
                is_currency=True,
            )
            self.kpi_avg.title_lbl.setText(gt("rep_kpi_avg_loan"))
            self.kpi_avg.value_lbl.setText(f"{avg_loans:.2f}")
            self.kpi_avg.sub_lbl.setText(gt("rep_kpi_avg_s"))

            if self._current_mode == 0:
                self._render_category_report(cat_rows)
            elif self._current_mode == 1:
                self._render_tier_report(tier_rows)
            elif self._current_mode == 2:
                self._render_staff_report(queries.get_staff_workload_report())
            else:
                self._render_top_books_report(
                    queries.get_top_borrowed_books_report(self.limit_spin.value())
                )
        except (ValueError, DatabaseError) as err:
            show_error(self, gt("err_db_title"), str(err))

    def _reset_table_columns(self, headers: list[str], stretch_cols: tuple[int, ...]) -> None:
        from PySide6.QtWidgets import QHeaderView

        self._current_headers = headers
        self.table.setSortingEnabled(False)
        self.table.clear()
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        hdr = self.table.horizontalHeader()
        hdr.setStretchLastSection(True)
        for col in range(len(headers)):
            hdr.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)

    def _prepare_chart(self, title: str) -> QChart:
        new_chart = QChart()
        anim_opt = (
            QChart.AnimationOption.SeriesAnimations
            if self._animate_charts
            else QChart.AnimationOption.NoAnimation
        )
        new_chart.setAnimationOptions(anim_opt)
        new_chart.setBackgroundVisible(False)
        new_chart.setMargins(QMargins(6, 6, 6, 6))
        new_chart.setTitle(title)
        new_chart.setTitleFont(serif_font(14, QFont.Weight.Bold))
        new_chart.setTitleBrush(QBrush(QColor("#221E1C")))
        new_chart.legend().setVisible(True)
        new_chart.legend().setAlignment(Qt.AlignmentFlag.AlignBottom)
        new_chart.legend().setFont(sans_font(11, QFont.Weight.DemiBold))
        new_chart.legend().setLabelColor(QColor("#3D3630"))
        self.chart = new_chart
        self.chart_view.setChart(new_chart)
        return new_chart

    def _render_category_report(self, rows: list[dict]) -> None:
        headers = [
            gt("col_category"),
            gt("rc_titles"),
            gt("rc_total_cp"),
            gt("rc_avail_cp"),
            gt("rc_loans"),
            gt("rc_avg_cp"),
        ]
        self._reset_table_columns(headers, stretch_cols=(0,))
        self.table.setRowCount(len(rows))
        self._current_export_rows = []

        for idx, r in enumerate(rows):
            vals = [
                r["category_name"],
                str(r["title_count"]),
                str(r["total_copies"]),
                str(r["available_copies"]),
                str(r["total_loans"]),
                f"{float(r['avg_copies']):.1f}",
            ]
            self._current_export_rows.append(vals)
            self.table.setItem(idx, 0, make_item(vals[0], bold=True, serif=True))
            self.table.setItem(
                idx, 1, make_item(vals[1], Qt.AlignmentFlag.AlignCenter, user_data=int(r["title_count"]))
            )
            self.table.setItem(
                idx, 2, make_item(vals[2], Qt.AlignmentFlag.AlignCenter, user_data=int(r["total_copies"]))
            )
            self.table.setItem(
                idx, 3, make_item(vals[3], Qt.AlignmentFlag.AlignCenter, color_hex="#245C38", bold=True, user_data=int(r["available_copies"]))
            )
            self.table.setItem(
                idx, 4, make_item(vals[4], Qt.AlignmentFlag.AlignCenter, color_hex="#875A19", bold=True, user_data=int(r["total_loans"]))
            )
            self.table.setItem(
                idx, 5, make_item(vals[5], Qt.AlignmentFlag.AlignCenter, user_data=float(r["avg_copies"]))
            )
        self.table.setSortingEnabled(True)
        self.sql_box.setPlainText(queries.REPORT_SQL_CATEGORY)

        # QtCharts: Kategori Kopya vs Ödünç Yatay Çubuk Grafiği
        self._prepare_chart(gt("rep_chart_cat"))
        set_copies = QBarSet(gt("rep_series_copies"))
        set_copies.setColor(QColor("#214234"))
        set_loans = QBarSet(gt("rep_series_loans"))
        set_loans.setColor(QColor("#C89B53"))

        cats: list[str] = []
        max_val = 1
        for r in reversed(rows[:8]):
            short_name = r["category_name"][:18]
            cats.append(short_name)
            cp = int(r["total_copies"])
            ln = int(r["total_loans"])
            set_copies.append(cp)
            set_loans.append(ln)
            max_val = max(max_val, cp, ln)

        series = QHorizontalBarSeries()
        series.append(set_copies)
        series.append(set_loans)
        self.chart.addSeries(series)

        ax_y = QBarCategoryAxis()
        ax_y.append(cats)
        ax_y.setLabelsFont(sans_font(10, QFont.Weight.DemiBold))
        ax_y.setLabelsColor(QColor("#3D3630"))

        ax_x = QValueAxis()
        ax_x.setRange(0, max_val + 4)
        ax_x.setLabelFormat("%d")
        ax_x.setLabelsFont(sans_font(10))
        ax_x.setLabelsColor(QColor("#6E655B"))

        self.chart.addAxis(ax_y, Qt.AlignmentFlag.AlignLeft)
        self.chart.addAxis(ax_x, Qt.AlignmentFlag.AlignBottom)
        series.attachAxis(ax_y)
        series.attachAxis(ax_x)

    def _render_tier_report(self, rows: list[dict]) -> None:
        headers = [
            gt("col_tier"),
            gt("rt_members"),
            gt("rt_active"),
            gt("rt_loans"),
            gt("rt_overdue"),
            gt("rt_avg_loans"),
            gt("rt_total_fines"),
            gt("rt_unpaid_fines"),
        ]
        self._reset_table_columns(headers, stretch_cols=(0,))
        self.table.setRowCount(len(rows))
        self._current_export_rows = []

        for idx, r in enumerate(rows):
            t_label = gval(r["membership_tier"])
            vals = [
                t_label,
                str(r["member_count"]),
                str(r["active_members"]),
                str(r["total_loans"]),
                str(r["overdue_loans"]),
                f"{float(r['avg_loans']):.2f}",
                f"${float(r['total_fines']):.2f}",
                f"${float(r['unpaid_fines']):.2f}",
            ]
            self._current_export_rows.append(vals)
            self.table.setItem(idx, 0, make_item(vals[0], bold=True, serif=True))
            self.table.setItem(idx, 1, make_item(vals[1], Qt.AlignmentFlag.AlignCenter, user_data=int(r["member_count"])))
            self.table.setItem(idx, 2, make_item(vals[2], Qt.AlignmentFlag.AlignCenter, color_hex="#245C38", user_data=int(r["active_members"])))
            self.table.setItem(idx, 3, make_item(vals[3], Qt.AlignmentFlag.AlignCenter, bold=True, user_data=int(r["total_loans"])))
            self.table.setItem(idx, 4, make_item(vals[4], Qt.AlignmentFlag.AlignCenter, color_hex="#962B1F", bold=True, user_data=int(r["overdue_loans"])))
            self.table.setItem(idx, 5, make_item(vals[5], Qt.AlignmentFlag.AlignCenter, user_data=float(r["avg_loans"])))
            self.table.setItem(idx, 6, make_item(vals[6], Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, bold=True, user_data=float(r["total_fines"])))
            self.table.setItem(idx, 7, make_item(vals[7], Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, color_hex="#962B1F", bold=True, user_data=float(r["unpaid_fines"])))
        self.table.setSortingEnabled(True)
        self.sql_box.setPlainText(queries.REPORT_SQL_TIER)

        # QtCharts: Üyelik Türüne Göre Ödünç Pasta Grafiği (QPieSeries)
        self._prepare_chart(gt("rep_chart_tier"))
        pie = QPieSeries()
        pie.setHoleSize(0.35)
        pie.setPieSize(0.72)
        for i, r in enumerate(rows):
            loans_cnt = max(0, int(r["total_loans"]))
            sl = pie.append(f"{r['membership_tier']} ({loans_cnt})", loans_cnt)
            sl.setColor(QColor(ARCHIVAL_CHART_COLORS[i % len(ARCHIVAL_CHART_COLORS)]))
            sl.setBorderColor(QColor("#FCF9F4"))
            sl.setLabelVisible(False)
        self.chart.addSeries(pie)

    def _render_staff_report(self, rows: list[dict]) -> None:
        headers = [
            gt("col_id"),
            gt("col_name"),
            gt("col_role"),
            gt("rs_processed"),
            gt("rs_active"),
            gt("rs_returned"),
            gt("rs_overdue"),
            gt("rs_fines"),
        ]
        self._reset_table_columns(headers, stretch_cols=(1, 2))
        self.table.setRowCount(len(rows))
        self._current_export_rows = []

        for idx, r in enumerate(rows):
            vals = [
                f"#{r['staff_id']}",
                r["staff_name"],
                gval(r["role"]),
                str(r["loans_processed"]),
                str(r["active_loans"] or 0),
                str(r["returned_loans"] or 0),
                str(r["overdue_loans"] or 0),
                f"${float(r['related_fines']):.2f}",
            ]
            self._current_export_rows.append(vals)
            self.table.setItem(idx, 0, make_item(vals[0], Qt.AlignmentFlag.AlignCenter, bold=True, user_data=int(r["staff_id"])))
            self.table.setItem(idx, 1, make_item(vals[1], bold=True, serif=True))
            self.table.setItem(idx, 2, make_item(vals[2]))
            self.table.setItem(idx, 3, make_item(vals[3], Qt.AlignmentFlag.AlignCenter, bold=True, color_hex="#214234", user_data=int(r["loans_processed"])))
            self.table.setItem(idx, 4, make_item(vals[4], Qt.AlignmentFlag.AlignCenter, user_data=int(r["active_loans"] or 0)))
            self.table.setItem(idx, 5, make_item(vals[5], Qt.AlignmentFlag.AlignCenter, color_hex="#245C38", user_data=int(r["returned_loans"] or 0)))
            self.table.setItem(idx, 6, make_item(vals[6], Qt.AlignmentFlag.AlignCenter, color_hex="#962B1F", user_data=int(r["overdue_loans"] or 0)))
            self.table.setItem(idx, 7, make_item(vals[7], Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, user_data=float(r["related_fines"])))
        self.table.setSortingEnabled(True)
        self.sql_box.setPlainText(queries.REPORT_SQL_STAFF)

        # QtCharts: Personel İşlem Çubuk Grafiği
        self._prepare_chart(gt("rep_chart_staff"))
        bar_set = QBarSet(gt("rs_processed"))
        bar_set.setColor(QColor("#214234"))
        names: list[str] = []
        max_v = 1
        for r in rows[:8]:
            parts = r["staff_name"].split()
            short = f"{parts[0]} {parts[-1][0]}." if len(parts) > 1 else r["staff_name"]
            names.append(short)
            cnt = int(r["loans_processed"])
            bar_set.append(cnt)
            max_v = max(max_v, cnt)

        series = QBarSeries()
        series.append(bar_set)
        self.chart.addSeries(series)

        ax_x = QBarCategoryAxis()
        ax_x.append(names)
        ax_x.setLabelsFont(sans_font(9, QFont.Weight.DemiBold))
        ax_x.setLabelsColor(QColor("#3D3630"))

        ax_y = QValueAxis()
        ax_y.setRange(0, max_v + 2)
        ax_y.setLabelFormat("%d")
        ax_y.setLabelsFont(sans_font(10))
        ax_y.setLabelsColor(QColor("#6E655B"))

        self.chart.addAxis(ax_x, Qt.AlignmentFlag.AlignBottom)
        self.chart.addAxis(ax_y, Qt.AlignmentFlag.AlignLeft)
        series.attachAxis(ax_x)
        series.attachAxis(ax_y)

    def _render_top_books_report(self, rows: list[dict]) -> None:
        headers = [
            gt("col_id"),
            gt("col_title"),
            gt("col_author"),
            gt("col_category"),
            gt("rb_borrows"),
            gt("col_stock"),
        ]
        self._reset_table_columns(headers, stretch_cols=(1, 2))
        self.table.setRowCount(len(rows))
        self._current_export_rows = []

        for idx, r in enumerate(rows):
            vals = [
                f"#{r['book_id']}",
                r["title"],
                r["author_name"],
                r["category_name"],
                str(r["borrow_count"]),
                r["stock"],
            ]
            self._current_export_rows.append(vals)
            self.table.setItem(idx, 0, make_item(vals[0], Qt.AlignmentFlag.AlignCenter, bold=True, user_data=int(r["book_id"])))
            self.table.setItem(idx, 1, make_item(vals[1], bold=True, serif=True))
            self.table.setItem(idx, 2, make_item(vals[2]))
            self.table.setItem(idx, 3, make_item(vals[3]))
            self.table.setItem(idx, 4, make_item(vals[4], Qt.AlignmentFlag.AlignCenter, bold=True, color_hex="#875A19", user_data=int(r["borrow_count"])))
            self.table.setItem(idx, 5, make_item(vals[5], Qt.AlignmentFlag.AlignCenter, bold=True, color_hex="#245C38"))
        self.table.setSortingEnabled(True)
        self.sql_box.setPlainText(queries.REPORT_SQL_TOP_BOOKS)

        # QtCharts: En Çok Ödünç Alınan Kitaplar Yatay Sıralama Grafiği
        self._prepare_chart(gt("rep_chart_top"))
        b_set = QBarSet(gt("rb_borrows"))
        b_set.setColor(QColor("#B07D32"))
        titles: list[str] = []
        max_v = 1
        for r in reversed(rows[:8]):
            t_short = r["title"][:20] + ("…" if len(r["title"]) > 20 else "")
            titles.append(t_short)
            cnt = int(r["borrow_count"])
            b_set.append(cnt)
            max_v = max(max_v, cnt)

        series = QHorizontalBarSeries()
        series.append(b_set)
        self.chart.addSeries(series)

        ax_y = QBarCategoryAxis()
        ax_y.append(titles)
        ax_y.setLabelsFont(sans_font(9, QFont.Weight.DemiBold))
        ax_y.setLabelsColor(QColor("#3D3630"))

        ax_x = QValueAxis()
        ax_x.setRange(0, max_v + 1)
        ax_x.setLabelFormat("%d")
        ax_x.setLabelsFont(sans_font(10))
        ax_x.setLabelsColor(QColor("#6E655B"))

        self.chart.addAxis(ax_y, Qt.AlignmentFlag.AlignLeft)
        self.chart.addAxis(ax_x, Qt.AlignmentFlag.AlignBottom)
        series.attachAxis(ax_y)
        series.attachAxis(ax_x)

    def _active_report_title(self) -> str:
        keys = ("rep_cat_tab", "rep_tier_tab", "rep_staff_tab", "rep_top_tab")
        return gt(keys[self._current_mode])

    def _on_export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            gt("rep_export_csv"),
            "library_report.csv",
            "CSV Files (*.csv)",
        )
        if not path:
            return
        out = Path(path)
        with out.open("w", newline="", encoding="utf-8-sig") as fp:
            writer = csv.writer(fp)
            writer.writerow(self._current_headers)
            writer.writerows(self._current_export_rows)
        show_info(self, gt("rep_export_ok_t"), gt("rep_export_ok_m", path=str(out)))

    def _on_export_pdf(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            gt("rep_export_pdf"),
            "library_analytical_report.pdf",
            "PDF Documents (*.pdf)",
        )
        if not path:
            return
        self.export_pdf_to_path(Path(path))
        show_info(self, gt("rep_export_ok_t"), gt("rep_export_ok_m", path=path))

    def export_pdf_to_path(self, target_path: Path) -> None:
        # QPdfWriter + QTextDocument ile Windows yazdırma biriktiricisine gerek duymadan PDF rapor üret
        writer = QPdfWriter(str(target_path))
        writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        writer.setPageOrientation(QPageLayout.Orientation.Landscape)
        writer.setResolution(300)

        ths = "".join(
            f"<th style='background:#FFFFFF;color:#000000;padding:6px 8px;border-top:1.5px solid #000000;border-bottom:1.5px solid #000000;text-align:left;'>{html.escape(h)}</th>"
            for h in self._current_headers
        )
        trs = ""
        for row in self._current_export_rows:
            tds = "".join(
                f"<td style='background:#FFFFFF;color:#000000;padding:5px 8px;border-bottom:0.5px solid #888888;'>{html.escape(c)}</td>"
                for c in row
            )
            trs += f"<tr>{tds}</tr>"

        sql_escaped = html.escape(self.sql_box.toPlainText())
        doc_html = f"""
        <html>
        <body style="font-family:'Times New Roman',Georgia,serif; color:#000000; background:#FFFFFF;">
            <h2 style="color:#000000; margin-bottom:2px; font-weight:bold;">
                Athenaeum Library - {html.escape(self._active_report_title())}
            </h2>
            <p style="color:#000000; font-size:10pt; margin-top:0;">
                Library Management System - Analytical Summary Report
            </p>
            <table width="100%" cellspacing="0" cellpadding="4" style="border-collapse:collapse; font-size:9.5pt;">
                <thead><tr>{ths}</tr></thead>
                <tbody>{trs}</tbody>
            </table>
            <h4 style="color:#000000; margin-top:16px; margin-bottom:4px;">
                Executed SQL Query
            </h4>
            <pre style="font-family:'Consolas','Courier New',monospace; background:#FFFFFF; color:#000000; padding:8px; border:1px solid #000000; font-size:8.5pt;">{sql_escaped}</pre>
        </body>
        </html>
        """
        doc = QTextDocument()
        doc.setHtml(doc_html)
        doc.print_(writer)
