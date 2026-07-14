"""Render README screenshots by driving the real app offscreen.

Usage:  QT_QPA_PLATFORM=offscreen python scripts/make_screenshots.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtWidgets import QApplication  # noqa: E402

from spilloverlab.app import theme  # noqa: E402
from spilloverlab.app.main_window import MainWindow  # noqa: E402
from spilloverlab.core import datatools  # noqa: E402
from spilloverlab.core.connectedness import connectedness, rolling_connectedness  # noqa: E402


def main() -> None:
    out = ROOT / "docs" / "screenshots"
    out.mkdir(parents=True, exist_ok=True)

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(theme.QSS)

    win = MainWindow()
    win.resize(1280, 800)
    win.show()

    # load the demo panel and compute synchronously (no worker thread here)
    win._load(str(ROOT / "data" / "sample_returns.csv"))
    panel = datatools.apply_transform(win.raw, datatools.TRANSFORMS[0])
    win.panel = panel
    res = connectedness(panel, lags=2, horizon=10)
    roll = rolling_connectedness(panel, window=200, lags=2, horizon=10, step=5)
    win._on_done(res, roll)
    app.processEvents()

    shots = {
        0: "connectedness_table.png",
        1: "spillover_network.png",
        2: "rolling_dynamics.png",
        3: "data_panel.png",
    }
    for tab, name in shots.items():
        win.tabs.setCurrentIndex(tab)
        app.processEvents()
        win.grab().save(str(out / name))
        print("saved", out / name)


if __name__ == "__main__":
    main()
