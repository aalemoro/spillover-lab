"""Visual identity for the SpilloverLab desktop app.

A light, paper-like workspace with navy ink and a single teal "signal"
accent. Numbers are set in a monospace face, as on a trading desk.
"""

INK = "#16233B"        # primary text, deep navy
PAPER = "#F5F6F8"      # app background
PANEL = "#FFFFFF"      # cards / views
LINE = "#E2E6ED"       # hairline borders
SIGNAL = "#0E7C66"     # accent: transmitters, primary action
SIGNAL_DARK = "#0A5F4E"
ALERT = "#C4453C"      # receivers / negative net
MUTED = "#68738A"      # secondary text
DIAG = "#EDF0F4"       # table diagonal shading

SANS = '"Segoe UI", "SF Pro Text", "Helvetica Neue", "DejaVu Sans", Arial, sans-serif'
MONO = '"Consolas", "Menlo", "DejaVu Sans Mono", monospace'

QSS = f"""
* {{
    font-family: {SANS};
    font-size: 13px;
    color: {INK};
}}
QMainWindow, QWidget#Central {{ background: {PAPER}; }}

/* ---------- sidebar ---------- */
QFrame#Sidebar {{
    background: {PANEL};
    border-right: 1px solid {LINE};
}}
QLabel#Wordmark {{ font-size: 17px; font-weight: 700; letter-spacing: 0.3px; }}
QLabel#Tagline  {{ color: {MUTED}; font-size: 11px; }}
QLabel[class="section"] {{
    color: {MUTED};
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.4px;
    margin-top: 10px;
}}
QLabel#TotalValue {{
    font-family: {MONO};
    font-size: 30px;
    font-weight: 700;
    color: {SIGNAL_DARK};
}}
QLabel#TotalCaption {{ color: {MUTED}; font-size: 11px; }}

/* ---------- controls ---------- */
QPushButton {{
    background: {PANEL};
    border: 1px solid {LINE};
    border-radius: 6px;
    padding: 7px 12px;
}}
QPushButton:hover {{ border-color: {MUTED}; }}
QPushButton#Primary {{
    background: {SIGNAL};
    border: 1px solid {SIGNAL};
    color: white;
    font-weight: 600;
}}
QPushButton#Primary:hover {{ background: {SIGNAL_DARK}; }}
QPushButton#Primary:disabled {{ background: {LINE}; border-color: {LINE}; color: {MUTED}; }}

QComboBox, QSpinBox {{
    background: {PANEL};
    border: 1px solid {LINE};
    border-radius: 6px;
    padding: 5px 8px;
}}
QComboBox:focus, QSpinBox:focus {{ border-color: {SIGNAL}; }}
QComboBox QAbstractItemView {{
    background: {PANEL};
    border: 1px solid {LINE};
    selection-background-color: {DIAG};
    selection-color: {INK};
}}

/* ---------- tabs ---------- */
QTabWidget::pane {{ border: 1px solid {LINE}; border-radius: 8px; background: {PANEL}; }}
QTabBar::tab {{
    background: transparent;
    color: {MUTED};
    padding: 8px 16px;
    margin-right: 4px;
    border: none;
    font-weight: 600;
}}
QTabBar::tab:selected {{ color: {INK}; border-bottom: 2px solid {SIGNAL}; }}
QTabBar::tab:hover {{ color: {INK}; }}

/* ---------- tables ---------- */
QTableView {{
    background: {PANEL};
    border: none;
    gridline-color: {LINE};
    font-family: {MONO};
    font-size: 12px;
}}
QHeaderView::section {{
    background: {PANEL};
    color: {MUTED};
    border: none;
    border-bottom: 1px solid {LINE};
    border-right: 1px solid {LINE};
    padding: 6px 8px;
    font-family: {SANS};
    font-weight: 700;
    font-size: 11px;
}}
QTableCornerButton::section {{ background: {PANEL}; border: none; border-bottom: 1px solid {LINE}; }}

QStatusBar {{ background: {PANEL}; border-top: 1px solid {LINE}; color: {MUTED}; }}
QToolTip {{ background: {INK}; color: white; border: none; padding: 5px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: {LINE}; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
"""
