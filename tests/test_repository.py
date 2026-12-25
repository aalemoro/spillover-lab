"""What the repository says about itself: the bundled panel, the README."""

import contextlib
import importlib.util
import io
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_bundled_panel_is_the_one_the_script_simulates(tmp_path):
    simulated = load_script("make_sample_data").simulate()
    path = tmp_path / "sample_returns.csv"
    simulated.to_csv(path, index_label="date", lineterminator="\n")
    bundled = (ROOT / "data" / "sample_returns.csv").read_bytes().replace(b"\r\n", b"\n")
    assert path.read_bytes() == bundled


def test_the_app_carries_the_same_panel():
    packaged = ROOT / "src" / "spilloverlab" / "app" / "assets" / "sample_returns.csv"
    assert packaged.read_bytes() == (ROOT / "data" / "sample_returns.csv").read_bytes()


def test_the_data_script_leaves_out_the_days_around_a_price_that_is_not_positive():
    import numpy as np

    days = pd.bdate_range("2020-04-16", periods=5)
    px = pd.DataFrame({"OIL": [19.87, 18.27, -37.63, 10.01, 13.78],
                       "GOLD": [1731.7, 1698.8, 1711.2, 1687.8, 1738.3]}, index=days)
    rets, not_positive = load_script("fetch_data").to_returns(px)
    # 17 April is a return between two positive prices, and so is 22 April;
    # the 20th and the 21st have none for oil and go for every series.
    assert list(rets.index) == [days[1], days[4]]
    assert rets.loc[days[1], "OIL"] == round(100 * np.log(18.27 / 19.87), 4)
    assert rets.loc[days[4], "GOLD"] == round(100 * np.log(1738.3 / 1687.8), 4)
    assert list(not_positive.index) == [days[2]]
    assert not_positive.loc[days[2], "OIL"] == -37.63

    # With positive prices nothing is left out but the first day.
    rets, not_positive = load_script("fetch_data").to_returns(px.abs())
    assert list(rets.index) == list(days[1:]) and not_positive.empty


def test_the_data_script_leaves_out_days_on_which_most_series_did_not_trade():
    import numpy as np

    days = pd.date_range("2024-01-04", periods=6)          # Thursday to Tuesday
    weekend = days.day_of_week >= 5
    px = pd.DataFrame({name: np.where(weekend, np.nan, 100.0 + np.arange(6)) for name in "ABCDE"}, index=days)
    px["BTC"] = 40_000.0 + np.arange(6)
    px.loc[days[4], "C"] = np.nan                           # one market closed on the Monday
    script = load_script("fetch_data")
    kept, closed = script.trading_days(px)
    assert list(closed) == list(days[weekend])
    assert list(kept.index) == list(days[~weekend])         # the Monday stays: five of six traded
    # Without the weekend rows, no series has a return of exactly zero but C,
    # on the day its market was closed.
    rets, _ = script.to_returns(kept.ffill(limit=3).dropna())
    assert (rets == 0).sum().to_dict() == {"A": 0, "B": 0, "C": 1, "D": 0, "E": 0, "BTC": 0}

    # Series that all trade every day keep every day.
    every_day = px[["BTC"]].assign(ETH=2_000.0 + np.arange(6), SOL=90.0 + np.arange(6))
    kept, closed = script.trading_days(every_day)
    assert len(kept) == 6 and len(closed) == 0


def blocks(language):
    return re.findall(rf"```{language}\n(.*?)```", README, flags=re.S)


def test_the_library_example_prints_what_the_readme_shows(monkeypatch):
    code = next(b for b in blocks("python") if "connectedness(panel" in b)
    shown = next(b for b in blocks("text") if b.startswith("       US_EQ"))
    monkeypatch.chdir(ROOT)
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        exec(compile(code, "README.md", "exec"), {})
    assert printed.getvalue() == shown


def test_the_csv_example_is_the_start_of_the_bundled_panel():
    shown = next(b for b in blocks("csv"))
    bundled = (ROOT / "data" / "sample_returns.csv").read_text().splitlines()
    assert shown.splitlines() == bundled[:3]


def test_the_figures_the_readme_gives_for_the_demo_panel():
    """Whole panel 73.4%. With the default window the rolling index sits
    around 47% before the simulated crisis and passes 80% inside it."""
    from spilloverlab.core.connectedness import connectedness, rolling_connectedness

    panel = pd.read_csv(ROOT / "data" / "sample_returns.csv", index_col=0, parse_dates=True)
    assert f"{connectedness(panel, lags=2, horizon=10).total:.1f}%" == "73.4%"
    total = rolling_connectedness(panel, window=200, lags=2, horizon=10, step=5)["total"]
    # Loadings start to rise at observation 640 (scripts/make_sample_data.py).
    calm = total[total.index < panel.index[640]]
    assert round(calm.mean()) == 47 and calm.max() < 52
    assert 81 < total.max() < 82
    assert "from about 47% to over 80%" in README


def test_the_pictures_the_readme_shows_exist():
    for path in re.findall(r"\]\((docs/[^)]+\.png)\)", README) + re.findall(r'src="([^"]+\.png)"', README):
        assert (ROOT / path).is_file(), path
