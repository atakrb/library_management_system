"""
Unified Entry Point for the COMP337 Library Management System.
Supports launching either the Rich Interactive Terminal CLI (Part 1)
or the CustomTkinter Modern Desktop GUI (Part 2) in English (EN) or Turkish (TR).

Usage:
    python src/main.py                # Launches Rich Terminal CLI
    python src/main.py --lang tr      # Launches Rich Terminal CLI in Turkish
    python src/main.py --gui          # Launches CustomTkinter Desktop GUI
    python src/main.py --gui --lang tr # Launches Desktop GUI in Turkish
    python src/main.py --choose       # Interactive mode & language selector
"""

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.i18n import set_lang


def parse_args() -> argparse.Namespace:
    """Parse command-line flags for selecting interface mode and initial language."""
    parser = argparse.ArgumentParser(
        description="COMP337 Library Management System (Dual-Interface CLI/GUI & Bilingual EN/TR)"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--cli",
        action="store_true",
        help="Launch the Rich interactive terminal CLI (default)",
    )
    group.add_argument(
        "--gui",
        action="store_true",
        help="Launch the CustomTkinter modern desktop GUI window",
    )
    group.add_argument(
        "--choose",
        action="store_true",
        help="Show a quick prompt to choose interface and language",
    )
    parser.add_argument(
        "--lang",
        choices=["en", "tr"],
        help="Set initial language ('en' for English, 'tr' for Turkish)",
    )
    return parser.parse_args()


def main() -> None:
    """Dispatch to either the Rich Terminal CLI or the CustomTkinter Desktop GUI."""
    args = parse_args()

    if args.lang:
        set_lang(args.lang)

    if args.gui:
        from src.ui.gui_app import run_desktop_gui
        run_desktop_gui()
        return

    if args.choose:
        print("\n=== COMP337 Library Management System — Mode & Language Selector ===")
        lang_choice = input("Select Language / Dil Seçin [en / tr] (default=en): ").strip().lower()
        if lang_choice in ("tr", "en"):
            set_lang(lang_choice)
        print("  [1] Rich Interactive Terminal CLI (Console Mode)")
        print("  [2] CustomTkinter Modern Desktop GUI (Window Mode)")
        selection = input("Select interface / Arayüz seçin (1 or 2, default=1): ").strip()
        if selection == "2":
            from src.ui.gui_app import run_desktop_gui
            run_desktop_gui()
            return

    from src.ui.menus import run_interactive_app
    run_interactive_app()


if __name__ == "__main__":
    main()
