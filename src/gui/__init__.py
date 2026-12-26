# PySide6 masaüstü arayüz başlatıcısı ve rol geçiş döngüsü

import sys

from PySide6.QtWidgets import QApplication, QDialog

from src.gui.icons import load_bundled_fonts, sans_font
from src.gui.login_dialog import LoginDialog
from src.gui.main_window import MainWindow
from src.gui.manager_window import ManagerWindow
from src.gui.theme import APP_STYLESHEET


def run_gui(db_info: dict) -> None:
    # Qt uygulamasını başlat; gömülü fontları yükle
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("LAU Dormitory System")
    app.setStyle("Fusion")
    load_bundled_fonts()
    app.setFont(sans_font(13))
    app.setStyleSheet(APP_STYLESHEET)

    while True:
        login = LoginDialog(db_info)
        result = login.exec()
        if result != QDialog.DialogCode.Accepted or not login.authenticated_role:
            break

        if login.authenticated_role == "manager":
            window = ManagerWindow(db_info=db_info)
        else:
            window = MainWindow(role="admin", db_info=db_info)
        window.show()
        app.exec()

        if not window.switch_role_requested:
            break
