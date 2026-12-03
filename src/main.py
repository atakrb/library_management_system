# COMP337 Kütüphane Yönetim Sistemi (Part 1) giriş dosyası

import sys
from pathlib import Path

# Proje kök dizinini import yoluna ekle
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.cli import authenticate, console, run_cli, run_manager_cli
from src.database import DatabaseError, initialize_database
from src.lang import t


def main() -> None:
    # Veritabanını başlat, giriş rolüne göre panel aç ve rol geçişini destekle
    try:
        info = initialize_database()
        while True:
            role = authenticate()
            if role is None:
                sys.exit(1)
            action = run_manager_cli(info) if role == "manager" else run_cli(info)
            if action != "switch":
                break
    except DatabaseError as err:
        console.print(f"[bold red][FATAL ERROR][/] {err}")
        sys.exit(1)
    except (KeyboardInterrupt, EOFError):
        console.print(f"\n[yellow]{t('session_closed')}[/]")


if __name__ == "__main__":
    main()
