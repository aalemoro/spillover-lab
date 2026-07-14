"""Launcher used for `python run_app.py` and for PyInstaller builds."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from spilloverlab.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
