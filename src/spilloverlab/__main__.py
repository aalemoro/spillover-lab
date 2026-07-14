"""Launch the SpilloverLab desktop app: `python -m spilloverlab`."""

import sys


def main() -> int:
    from PySide6.QtWidgets import QApplication

    from .app import theme
    from .app.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("SpilloverLab")
    app.setStyle("Fusion")
    app.setStyleSheet(theme.QSS)

    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
