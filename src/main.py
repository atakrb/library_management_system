# Kütüphane Yönetim Sistemi uygulama giriş dosyası

import sys
from pathlib import Path

# Proje kök dizinini import yoluna ekle
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.database import DatabaseError, initialize_database


def _run_cli_mode(info: dict) -> None:
    # Terminal arayüzünü çalıştır (--cli bayrağı ile)
    from src.cli import authenticate, console, run_cli, run_manager_cli
    from src.lang import t

    try:
        while True:
            role = authenticate()
            if role is None:
                sys.exit(1)
            action = run_manager_cli(info) if role == "manager" else run_cli(info)
            if action != "switch":
                break
    except (KeyboardInterrupt, EOFError):
        console.print(f"\n[yellow]{t('session_closed')}[/]")


def main() -> None:
    # Veritabanını başlat; varsayılan olarak PySide6 GUI'yi, '--cli' verilirse konsol panelini aç
    use_cli = "--cli" in sys.argv
    try:
        info = initialize_database()
        if use_cli:
            _run_cli_mode(info)
        else:
            from src.gui import run_gui

            run_gui(info)
    except DatabaseError as err:
        print(f"[FATAL ERROR] {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
