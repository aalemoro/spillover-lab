"""The desktop app, driven without a screen: the same widgets, buttons and
background worker as on a desktop, on Qt's offscreen platform.

Skipped where PySide6 is not installed (the core has no need of it).
"""

import os
import time

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from spilloverlab.app import theme  # noqa: E402
from spilloverlab.app.main_window import MainWindow  # noqa: E402
from spilloverlab.core import datatools  # noqa: E402


@pytest.fixture(scope="module")
def app():
    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(theme.QSS)
    return app


@pytest.fixture
def boxes(monkeypatch):
    """The message boxes the app would have shown, instead of showing them."""
    shown = []
    for kind in ("warning", "critical"):
        monkeypatch.setattr(
            QMessageBox, kind,
            staticmethod(lambda parent, title, text, *rest, kind=kind: shown.append((kind, title, text))),
        )
    return shown


@pytest.fixture
def window(app, boxes):
    win = MainWindow()
    win.show()
    yield win
    if win.worker is not None:
        win.worker.wait()
    win.close()


def run(app, win, timeout=120):
    """Press "Run analysis" and wait for the worker to hand its result back."""
    assert win.btn_run.isEnabled()
    win.btn_run.click()
    deadline = time.monotonic() + timeout
    while not win.btn_run.isEnabled() and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.01)
    app.processEvents()
    assert win.btn_run.isEnabled(), "the analysis did not finish"


def write_panel(tmp_path, rows, names=("A", "B", "C"), seed=0):
    rng = np.random.default_rng(seed)
    frame = pd.DataFrame(rng.standard_normal((rows, len(names))),
                         index=pd.bdate_range("2024-01-01", periods=rows), columns=list(names))
    path = tmp_path / f"panel-{rows}.csv"
    frame.to_csv(path, index_label="date")
    return str(path)


def table(view):
    model = view.model()
    rows = [model.headerData(r, Qt.Vertical) for r in range(model.rowCount())]
    columns = [model.headerData(c, Qt.Horizontal) for c in range(model.columnCount())]
    cells = [[model.data(model.index(r, c)) for c in range(model.columnCount())]
             for r in range(model.rowCount())]
    return rows, columns, cells


def rolling_title(win):
    return win.roll_canvas.figure.axes[0].get_title(loc="left")


def test_a_new_window_waits_for_data(window):
    assert not window.btn_run.isEnabled()
    assert window.lbl_file.text() == "No data loaded"
    assert window.lbl_total.text() == "\u2014"
    assert [window.tabs.tabText(i) for i in range(window.tabs.count())] == [
        "Connectedness table", "Spillover network", "Rolling dynamics", "Data",
    ]
    assert [window.cmb_transform.itemText(i) for i in range(4)] == list(datatools.TRANSFORMS)


def test_demo_panel_then_run_analysis(app, window, boxes):
    """The two clicks of the README's quick start."""
    window.btn_demo.click()
    assert window.lbl_file.text() == "sample_returns.csv\n1500 obs \u00d7 6 series"
    run(app, window)
    assert boxes == []
    assert window.lbl_total.text() == "73.4%"
    assert window.statusBar().currentMessage() == (
        "Done \u2014 VAR(2), H=10, 1500 obs, total connectedness 73.4%."
    )
    rows, columns, cells = table(window.table_view)
    assert rows == ["US_EQ", "EU_EQ", "JP_EQ", "GOLD", "OIL", "BTC", "TO", "NET"]
    assert columns == ["US_EQ", "EU_EQ", "JP_EQ", "GOLD", "OIL", "BTC", "FROM"]
    assert cells[0] == ["23.5", "20.3", "19.2", "13.0", "13.5", "10.6", "76.5"]
    assert cells[6][-1] == "73.4"          # the total index, bottom right of TO
    assert cells[7][-1] == ""              # NET has no total
    assert rolling_title(window) == "Rolling window of 200 observations"
    # The table on screen is the one the library computes.
    expected = window.last_result.table()
    assert cells[2][:6] == [f"{v:.1f}" for v in expected.iloc[2, :6]]


def test_the_chart_names_the_window_that_was_used(app, window, boxes, tmp_path):
    """With 150 observations the window is cut to 140; the chart used to say
    200, the figure in the box."""
    window._load(write_panel(tmp_path, 150))
    run(app, window)
    assert boxes == []
    assert window.window_used == 140
    assert rolling_title(window) == "Rolling window of 140 observations"


def test_a_panel_too_short_for_a_window_still_gets_its_table(app, window, boxes, tmp_path):
    """55 observations used to end in "Estimation failed: window must be
    shorter than the sample", with no table at all."""
    window._load(write_panel(tmp_path, 300))
    run(app, window)
    assert rolling_title(window) == "Rolling window of 200 observations"

    window._load(write_panel(tmp_path, 55))
    run(app, window)
    assert boxes == []
    assert window.lbl_total.text().endswith("%")
    assert table(window.table_view)[0] == ["A", "B", "C", "TO", "NET"]
    # The chart of the panel before is gone, and the tab says why.
    texts = [t.get_text() for ax in window.roll_canvas.figure.axes for t in ax.texts]
    assert texts == ["No rolling window fits: the panel has 55 observations and a window takes 60.\n"
                     "The table and the network use the whole panel."]


def test_what_cannot_be_estimated_is_said_in_a_box(app, window, boxes, tmp_path):
    window._load(write_panel(tmp_path, 300, names=("AAPL", "NET", "DDOG")))
    run(app, window)
    assert [(kind, title) for kind, title, _ in boxes] == [("critical", "Estimation failed")]
    assert "named 'NET'" in boxes[0][2] and "rename that column" in boxes[0][2]
    assert window.statusBar().currentMessage() == "Estimation failed."


def test_prices_that_are_not_positive_are_named_before_estimating(app, window, boxes, tmp_path):
    frame = pd.DataFrame({"OIL": [20.0, 18.0, -37.63, 10.0], "GOLD": [1700.0, 1690.0, 1710.0, 1705.0]},
                         index=pd.bdate_range("2020-04-16", periods=4))
    path = tmp_path / "prices.csv"
    frame.to_csv(path, index_label="date")
    window._load(str(path))
    window.cmb_transform.setCurrentIndex(1)
    window.btn_run.click()
    assert [(kind, title) for kind, title, _ in boxes] == [("warning", "Transform failed")]
    assert "'OIL' is -37.63 on 2020-04-20" in boxes[0][2]
    assert window.btn_run.isEnabled()


def test_a_file_that_is_not_a_panel_is_refused_at_loading(window, boxes, tmp_path):
    path = tmp_path / "one.csv"
    path.write_text("date,A\n2024-01-01,1.0\n")
    window._load(str(path))
    assert boxes == [("warning", "Could not load file", "need a date column plus at least two series")]
    assert not window.btn_run.isEnabled()
