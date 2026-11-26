"""
Dedicated Desktop GUI Entry Point (Part 2 Frontend).
Launches the CustomTkinter Desktop Application directly while sharing
the exact same backend (`library_service.py`) and database (`library.db`)
as the Terminal CLI (`src/main.py`).

Run with:
    python src/gui_main.py
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ui.gui_app import run_desktop_gui


def main() -> None:
    """Launch the CustomTkinter Desktop GUI."""
    run_desktop_gui()


if __name__ == "__main__":
    main()
