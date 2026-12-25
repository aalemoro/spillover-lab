"""Main window of the SpilloverLab desktop app."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, QThread, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QIcon
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFrame, QHBoxLayout, QHeaderView, QLabel,
    QMainWindow, QMessageBox, QPushButton, QSpinBox, QSplitter, QTableView,
    QTabWidget, QVBoxLayout, QWidget,
)

from ..core import datatools
from ..core.connectedness import (
    ConnectednessResult, connectedness, rolling_connectedness,
)
from . import theme
from .plots import NetworkCanvas, RollingCanvas

ASSETS = Path(__file__).resolve().parent / "assets"


# --------------------------------------------------------------------------
# table models
# --------------------------------------------------------------------------
class FrameModel(QAbstractTableModel):
    """Read-only Qt model over a pandas DataFrame with optional heat shading
    for the Diebold-Yilmaz connectedness table."""

    def __init__(self, df: pd.DataFrame, heat: bool = False, decimals: int = 2):
        super().__init__()
        self._df = df
        self._heat = heat
        self._dec = decimals
        if heat:
            core = df.iloc[:-2, :-1].to_numpy(dtype=float)
            off = core.copy()
            np.fill_diagonal(off, np.nan)
            self._vmax = np.nanmax(off) if off.size else 1.0

    # Qt plumbing -----------------------------------------------------------
    def rowCount(self, parent=QModelIndex()):
        return len(self._df)

    def columnCount(self, parent=QModelIndex()):
        return self._df.shape[1]

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            return str(self._df.columns[section])
        return str(self._df.index[section])

    def data(self, index, role=Qt.DisplayRole):
        r, c = index.row(), index.column()
        val = self._df.iat[r, c]

        if role == Qt.DisplayRole:
            if pd.isna(val):
                return ""
            if isinstance(val, (int, np.integer)):
                return str(int(val))
            return f"{val:.{self._dec}f}"

        if role == Qt.TextAlignmentRole:
            return int(Qt.AlignRight | Qt.AlignVCenter)

        if self._heat and role == Qt.BackgroundRole:
            return self._heat_color(r, c, val)
        if self._heat and role == Qt.FontRole and self._is_margin(r, c):
            f = QFont()
            f.setBold(True)
            return f
        return None

    # shading ---------------------------------------------------------------
    def _is_margin(self, r: int, c: int) -> bool:
        return (
            self._df.index[r] in ("TO", "NET")
            or self._df.columns[c] == "FROM"
        )

    def _heat_color(self, r: int, c: int, val) -> QBrush | None:
        if pd.isna(val):
            return None
        row_name, col_name = self._df.index[r], self._df.columns[c]

        if row_name == "NET" or (col_name == "FROM" and row_name == "NET"):
            base = QColor(theme.SIGNAL) if val >= 0 else QColor(theme.ALERT)
            base.setAlphaF(0.16)
            return QBrush(base)
        if row_name in ("TO",) or col_name == "FROM":
            base = QColor(theme.DIAG)
            return QBrush(base)
        if row_name == col_name:  # own-variance share on the diagonal
            return QBrush(QColor(theme.DIAG))

        # off-diagonal pairwise cell: teal ramp by magnitude
        share = float(val) / self._vmax if self._vmax else 0.0
        base = QColor(theme.SIGNAL)
        base.setAlphaF(min(0.06 + 0.50 * share, 0.62))
        return QBrush(base)


def _make_table(model: FrameModel) -> QTableView:
    view = QTableView()
    view.setModel(model)
    view.setAlternatingRowColors(False)
    view.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    view.verticalHeader().setDefaultSectionSize(30)
    view.setEditTriggers(QTableView.NoEditTriggers)
    view.setSelectionMode(QTableView.NoSelection)
    view.setShowGrid(True)
    return view


# --------------------------------------------------------------------------
# background worker (rolling windows can take a few seconds)
# --------------------------------------------------------------------------
class AnalysisWorker(QThread):
    finished_ok = Signal(object, object)   # ConnectednessResult, rolling df
    failed = Signal(str)

    def __init__(self, panel: pd.DataFrame, lags: int, horizon: int,
                 window: int, step: int):
        super().__init__()
        self.panel, self.lags, self.horizon = panel, lags, horizon
        self.window, self.step = window, step

    def run(self):
        try:
            res = connectedness(self.panel, lags=self.lags, horizon=self.horizon)
            if self.window < len(self.panel):
                roll = rolling_connectedness(
                    self.panel, window=self.window, lags=self.lags,
                    horizon=self.horizon, step=self.step,
                )
            else:
                # Too few observations for a single window: the table and
                # the network can still be shown.
                roll = pd.DataFrame()
            self.finished_ok.emit(res, roll)
        except Exception as exc:  # surfaced in the UI
            self.failed.emit(str(exc))


# --------------------------------------------------------------------------
# main window
# --------------------------------------------------------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SpilloverLab")
        self.resize(1280, 800)
        icon_path = ASSETS / "icon.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.raw: pd.DataFrame | None = None
        self.panel: pd.DataFrame | None = None
        self.worker: AnalysisWorker | None = None
        # The rolling window of the last analysis, which is shorter than the
        # one asked for when the panel is short.
        self.window_used: int | None = None

        central = QWidget(objectName="Central")
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_sidebar())
        root.addWidget(self._build_main(), stretch=1)
        self.setCentralWidget(central)
        self.statusBar().showMessage("Open a CSV to begin \u2014 or load the bundled demo panel.")

    # sidebar ---------------------------------------------------------------
    def _build_sidebar(self) -> QFrame:
        side = QFrame(objectName="Sidebar")
        side.setFixedWidth(268)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(18, 18, 18, 18)
        lay.setSpacing(8)

        lay.addWidget(QLabel("SpilloverLab", objectName="Wordmark"))
        lay.addWidget(QLabel("Volatility connectedness toolkit", objectName="Tagline"))

        def section(text: str) -> QLabel:
            lab = QLabel(text.upper())
            lab.setProperty("class", "section")
            return lab

        lay.addWidget(section("Data"))
        self.btn_open = QPushButton("Open CSV\u2026")
        self.btn_open.clicked.connect(self.open_csv)
        lay.addWidget(self.btn_open)
        self.btn_demo = QPushButton("Load demo panel")
        self.btn_demo.clicked.connect(self.load_demo)
        lay.addWidget(self.btn_demo)
        self.lbl_file = QLabel("No data loaded")
        self.lbl_file.setObjectName("Tagline")
        self.lbl_file.setWordWrap(True)
        lay.addWidget(self.lbl_file)

        lay.addWidget(section("Transform"))
        self.cmb_transform = QComboBox()
        self.cmb_transform.addItems(datatools.TRANSFORMS)
        lay.addWidget(self.cmb_transform)

        lay.addWidget(section("Model"))
        self.spn_lags = self._spin(1, 10, 2, "Lags of the VAR")
        self.spn_horizon = self._spin(2, 50, 10, "Forecast horizon of the variance decomposition, in steps")
        self.spn_window = self._spin(60, 1000, 200, "Observations in a rolling window")
        self.spn_step = self._spin(1, 50, 5, "Observations between two rolling windows")
        # Captions short enough for the sidebar: the longer ones used to be
        # cut off ("Forecast horizon H (ste"). The tooltips say the rest.
        for spin, caption in (
            (self.spn_lags, "VAR order p"),
            (self.spn_horizon, "Horizon H (steps)"),
            (self.spn_window, "Rolling window (obs)"),
            (self.spn_step, "Rolling step (obs)"),
        ):
            row = QHBoxLayout()
            cap = QLabel(caption)
            cap.setToolTip(spin.toolTip())
            row.addWidget(cap, stretch=1)
            row.addWidget(spin)
            lay.addLayout(row)

        self.btn_run = QPushButton("Run analysis", objectName="Primary")
        self.btn_run.setEnabled(False)
        self.btn_run.clicked.connect(self.run_analysis)
        lay.addSpacing(6)
        lay.addWidget(self.btn_run)

        lay.addStretch(1)
        self.lbl_total = QLabel("\u2014", objectName="TotalValue")
        cap = QLabel("TOTAL CONNECTEDNESS INDEX", objectName="TotalCaption")
        lay.addWidget(self.lbl_total)
        lay.addWidget(cap)
        return side

    @staticmethod
    def _spin(lo: int, hi: int, val: int, tooltip: str) -> QSpinBox:
        s = QSpinBox()
        s.setRange(lo, hi)
        s.setValue(val)
        s.setToolTip(tooltip)
        s.setFixedWidth(74)
        return s

    # main area --------------------------------------------------------------
    def _build_main(self) -> QWidget:
        wrap = QWidget(objectName="Central")
        lay = QVBoxLayout(wrap)
        lay.setContentsMargins(16, 16, 16, 10)

        self.tabs = QTabWidget()
        self.tab_table = QWidget()
        self.tab_net = QWidget()
        self.tab_roll = QWidget()
        self.tab_data = QWidget()
        self.tabs.addTab(self.tab_table, "Connectedness table")
        self.tabs.addTab(self.tab_net, "Spillover network")
        self.tabs.addTab(self.tab_roll, "Rolling dynamics")
        self.tabs.addTab(self.tab_data, "Data")
        lay.addWidget(self.tabs)

        # table tab
        tl = QVBoxLayout(self.tab_table)
        self.table_view = _make_table(FrameModel(pd.DataFrame()))
        hint = QLabel(
            "Rows: variance of i explained by shocks to j (percent). "
            "FROM = received from others \u00b7 TO = transmitted to others \u00b7 "
            "NET = TO \u2212 FROM. Bottom-right cell of TO = total index."
        )
        hint.setObjectName("Tagline")
        hint.setWordWrap(True)
        tl.addWidget(self.table_view)
        tl.addWidget(hint)

        # network tab
        nl = QVBoxLayout(self.tab_net)
        self.net_canvas = NetworkCanvas()
        nl.addWidget(self.net_canvas)

        # rolling tab
        rl = QVBoxLayout(self.tab_roll)
        self.roll_canvas = RollingCanvas()
        rl.addWidget(self.roll_canvas)

        # data tab
        dl = QVBoxLayout(self.tab_data)
        split = QSplitter(Qt.Vertical)
        self.data_view = _make_table(FrameModel(pd.DataFrame()))
        self.stats_view = _make_table(FrameModel(pd.DataFrame()))
        split.addWidget(self.data_view)
        split.addWidget(self.stats_view)
        split.setSizes([420, 220])
        dl.addWidget(split)
        return wrap

    # actions -----------------------------------------------------------------
    def open_csv(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open panel CSV", "", "CSV files (*.csv);;All files (*)"
        )
        if path:
            self._load(path)

    def load_demo(self):
        demo = Path(__file__).resolve().parents[3] / "data" / "sample_returns.csv"
        # installed layout: fall back to packaged copy
        if not demo.exists():
            demo = ASSETS / "sample_returns.csv"
        self._load(str(demo))

    def _load(self, path: str):
        try:
            self.raw = datatools.load_panel(path)
        except Exception as exc:
            QMessageBox.warning(self, "Could not load file", str(exc))
            return
        self.lbl_file.setText(
            f"{Path(path).name}\n{self.raw.shape[0]} obs \u00d7 "
            f"{self.raw.shape[1]} series"
        )
        self.btn_run.setEnabled(True)
        self._refresh_data_tab(self.raw)
        self.statusBar().showMessage(
            f"Loaded {Path(path).name} \u2014 choose a transform and run the analysis."
        )
        self.lbl_total.setText("\u2014")

    def _refresh_data_tab(self, df: pd.DataFrame):
        shown = df.copy()
        shown.index = shown.index.astype(str)
        self.data_view.setModel(FrameModel(shown.tail(300), decimals=3))
        self.stats_view.setModel(FrameModel(datatools.summary_stats(df)))

    def run_analysis(self):
        if self.raw is None:
            return
        try:
            self.panel = datatools.apply_transform(
                self.raw, self.cmb_transform.currentText()
            )
        except Exception as exc:
            QMessageBox.warning(self, "Transform failed", str(exc))
            return

        window = min(self.spn_window.value(), max(len(self.panel) - 10, 60))
        self.window_used = window
        self.btn_run.setEnabled(False)
        self.btn_run.setText("Estimating\u2026")
        self.statusBar().showMessage(
            f"Estimating VAR({self.spn_lags.value()}), H={self.spn_horizon.value()}, "
            f"rolling window {window}\u2026"
        )
        self.worker = AnalysisWorker(
            self.panel, self.spn_lags.value(), self.spn_horizon.value(),
            window, self.spn_step.value(),
        )
        self.worker.finished_ok.connect(self._on_done)
        self.worker.failed.connect(self._on_failed)
        self.worker.start()

    def _on_done(self, res: ConnectednessResult, roll: pd.DataFrame):
        self.btn_run.setEnabled(True)
        self.btn_run.setText("Run analysis")
        self.lbl_total.setText(f"{res.total:.1f}%")
        self.table_view.setModel(FrameModel(res.table(), heat=True, decimals=1))
        self.net_canvas.show_result(res)
        window = self.window_used or self.spn_window.value()
        if roll.empty:
            self.roll_canvas.show_message(
                f"No rolling window fits: the panel has {len(self.panel)} observations "
                f"and a window takes {window}.\nThe table and the network use the whole panel."
            )
        else:
            self.roll_canvas.show_result(roll, window=window)
        self._refresh_data_tab(self.panel)
        self.statusBar().showMessage(
            f"Done \u2014 VAR({res.lags}), H={res.horizon}, "
            f"{len(self.panel)} obs, total connectedness {res.total:.1f}%."
        )
        self.last_result, self.last_roll = res, roll

    def _on_failed(self, msg: str):
        self.btn_run.setEnabled(True)
        self.btn_run.setText("Run analysis")
        self.statusBar().showMessage("Estimation failed.")
        QMessageBox.critical(self, "Estimation failed", msg)
