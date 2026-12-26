# Kullanıcı giriş penceresi (admin ve manager rolleri)

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.cli import CREDENTIALS, MAX_LOGIN_ATTEMPTS
from src.gui.animations import AnimatedDialog
from src.gui.i18n import gt, toggle_lang
from src.gui.icons import fa_icon, fa_pixmap, serif_font
from src.gui.theme import ModernCheckBox, show_error


class LoginDialog(AnimatedDialog):
    # Kütüphane Masası (admin) ve Yönetici (manager) giriş penceresi

    def __init__(self, db_info: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.db_info = db_info
        self.authenticated_role: str | None = None
        self.attempts_used = 0

        self.setModal(True)
        self.setFixedSize(480, 465)
        self._build_ui()
        self.retranslate_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 22, 28, 22)
        root.setSpacing(14)

        # Üst satır: Veritabanı durumu + Dil butonu
        top_row = QHBoxLayout()
        self.db_lbl = QLabel()
        self.db_lbl.setObjectName("DbBadge")
        self.db_lbl.setFixedHeight(28)

        self.lang_btn = QPushButton()
        self.lang_btn.setAutoDefault(False)
        self.lang_btn.setDefault(False)
        self.lang_btn.setIcon(fa_icon("globe", "#3D3630", 13))
        self.lang_btn.setIconSize(QSize(14, 14))
        self.lang_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lang_btn.clicked.connect(self._on_toggle_lang)

        top_row.addWidget(self.db_lbl)
        top_row.addStretch()
        top_row.addWidget(self.lang_btn)
        root.addLayout(top_row)

        # Giriş Kartı
        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(26, 22, 26, 22)
        card_layout.setSpacing(10)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(12)
        emblem = QLabel()
        emblem.setFixedSize(44, 44)
        emblem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        emblem.setStyleSheet(
            "background-color: #F2EAE0; border-radius: 11px; border: 1px solid #E4D7C5;"
        )
        emblem.setPixmap(fa_pixmap("brand-owl", color="#5B4431", size=24))

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.heading_lbl = QLabel()
        self.heading_lbl.setFont(serif_font(20, QFont.Weight.Bold))
        self.desc_lbl = QLabel()
        self.desc_lbl.setObjectName("MutedText")
        self.desc_lbl.setWordWrap(True)
        title_col.addWidget(self.heading_lbl)
        title_col.addWidget(self.desc_lbl)

        brand_row.addWidget(emblem)
        brand_row.addLayout(title_col, 1)
        card_layout.addLayout(brand_row)
        card_layout.addSpacing(4)

        self.user_lbl = QLabel()
        self.user_lbl.setObjectName("FieldLabel")
        self.user_input = QLineEdit()
        self.user_input.setMinimumHeight(37)
        self.user_input.addAction(
            fa_icon("users", "#6E655B", 13),
            QLineEdit.ActionPosition.LeadingPosition,
        )

        self.pass_lbl = QLabel()
        self.pass_lbl.setObjectName("FieldLabel")
        self.pass_input = QLineEdit()
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pass_input.setMinimumHeight(37)
        self.pass_input.addAction(
            fa_icon("key", "#6E655B", 13),
            QLineEdit.ActionPosition.LeadingPosition,
        )

        opts_row = QHBoxLayout()
        self.show_pw_chk = ModernCheckBox()
        self.show_pw_chk.toggled.connect(self._on_toggle_password)
        self.attempts_lbl = QLabel()
        self.attempts_lbl.setObjectName("MutedText")
        opts_row.addWidget(self.show_pw_chk)
        opts_row.addStretch()
        opts_row.addWidget(self.attempts_lbl)

        self.error_lbl = QLabel("")
        self.error_lbl.setStyleSheet("color: #B34B3E; font-size: 12px; font-weight: 700;")
        self.error_lbl.setWordWrap(True)
        self.error_lbl.setVisible(False)

        self.login_btn = QPushButton()
        self.login_btn.setObjectName("PrimaryBtn")
        self.login_btn.setAutoDefault(False)
        self.login_btn.setDefault(False)
        self.login_btn.setIcon(fa_icon("lock", "#FAF7F0", 13))
        self.login_btn.setIconSize(QSize(14, 14))
        self.login_btn.setMinimumHeight(40)
        self.login_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_btn.clicked.connect(self._on_submit)

        self.user_input.returnPressed.connect(self.pass_input.setFocus)
        self.pass_input.returnPressed.connect(self._on_submit)

        card_layout.addWidget(self.user_lbl)
        card_layout.addWidget(self.user_input)
        card_layout.addWidget(self.pass_lbl)
        card_layout.addWidget(self.pass_input)
        card_layout.addLayout(opts_row)
        card_layout.addWidget(self.error_lbl)
        card_layout.addSpacing(4)
        card_layout.addWidget(self.login_btn)
        root.addWidget(card)

        self.hint_lbl = QLabel()
        self.hint_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_lbl.setObjectName("MutedText")
        self.hint_lbl.setWordWrap(True)
        self.hint_lbl.setStyleSheet("color: #6E655B; font-size: 11px;")
        root.addWidget(self.hint_lbl)

    def retranslate_ui(self) -> None:
        self.setWindowTitle(gt("login_win_title"))
        self.db_lbl.setText(
            gt("db_badge", db=self.db_info.get("db_name", "library.db"))
        )
        self.lang_btn.setText(gt("btn_lang"))
        self.heading_lbl.setText(gt("login_heading"))
        self.desc_lbl.setText(gt("login_desc"))
        self.user_lbl.setText(gt("login_user"))
        self.user_input.setPlaceholderText(gt("login_user_ph"))
        self.pass_lbl.setText(gt("login_pass"))
        self.pass_input.setPlaceholderText(gt("login_pass_ph"))
        self.show_pw_chk.setText(gt("login_show_pw"))
        self.login_btn.setText(gt("login_btn"))
        self.hint_lbl.setText(gt("login_demo_hint"))
        self._update_attempts_label()

    def _update_attempts_label(self) -> None:
        left = max(0, MAX_LOGIN_ATTEMPTS - self.attempts_used)
        self.attempts_lbl.setText(gt("login_attempts", left=left, total=MAX_LOGIN_ATTEMPTS))

    def _on_toggle_password(self, checked: bool) -> None:
        mode = QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        self.pass_input.setEchoMode(mode)

    def _on_toggle_lang(self) -> None:
        toggle_lang()
        self.retranslate_ui()

    def _on_submit(self) -> None:
        username = self.user_input.text().strip().lower()
        password = self.pass_input.text().strip()

        if not username or not password:
            self.error_lbl.setText(gt("login_err_empty"))
            self.error_lbl.setVisible(True)
            return

        matched = CREDENTIALS.get(username)
        if matched and password == matched[0]:
            self.authenticated_role = matched[1]
            self.accept()
            return

        self.attempts_used += 1
        left = MAX_LOGIN_ATTEMPTS - self.attempts_used
        self._update_attempts_label()

        if left <= 0:
            show_error(self, gt("login_win_title"), gt("login_locked"))
            self.authenticated_role = None
            self.reject()
            return

        self.error_lbl.setText(gt("login_err_bad", left=left, total=MAX_LOGIN_ATTEMPTS))
        self.error_lbl.setVisible(True)
        self.pass_input.clear()
        self.pass_input.setFocus()
