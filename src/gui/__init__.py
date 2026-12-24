# PySide6 masaüstü arayüz başlatıcısı ve rol geçiş döngüsü

import sys

from PySide6.QtWidgets import QApplication, QDialog

from src.gui.icons import load_bundled_fonts, sans_font
from src.gui.login_dialog import LoginDialog
from src.gui.main_window import MainWindow
from src.gui.theme import APP_STYLESHEET


def run_gui(db_info: dict) -> None:
    # Qt uygulamasını başlat; gömülü Lora, Plus Jakarta Sans ve FontAwesome 6 fontlarını yükle
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("Athenaeum Library Management System")
    app.setStyle("Fusion")
    load_bundled_fonts()
    app.setFont(sans_font(13))
    app.setStyleSheet(APP_STYLESHEET)

    while True:
        login = LoginDialog(db_info)
        result = login.exec()
        if result != QDialog.DialogCode.Accepted or not login.authenticated_role:
            break

        window = MainWindow(role=login.authenticated_role, db_info=db_info)
        window.show()
        app.exec()

        if not window.switch_role_requested:
            break
