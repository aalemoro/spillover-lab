"""Reading a panel from a CSV file and turning prices into returns."""

import numpy as np
import pandas as pd
import pytest

from spilloverlab.core.datatools import (
    TRANSFORMS, apply_transform, load_panel, log_returns, summary_stats,
)

PRICES = pd.DataFrame(
    {"P1": [100.0, 101.0, 102.5, 99.0], "P2": [50.0, 49.0, 49.5, 51.0]},
    index=pd.bdate_range("2024-01-01", periods=4),
)


def write(tmp_path, text):
    path = tmp_path / "panel.csv"
    path.write_text(text)
    return path


def test_log_returns_and_the_two_volatility_proxies():
    r = apply_transform(PRICES, TRANSFORMS[1])
    expected = 100 * np.log(PRICES.to_numpy()[1:] / PRICES.to_numpy()[:-1])
    assert list(r.index) == list(PRICES.index[1:])
    assert np.allclose(r, expected)
    assert np.allclose(apply_transform(PRICES, TRANSFORMS[2]), np.abs(expected))
    assert np.allclose(apply_transform(PRICES, TRANSFORMS[3]), expected ** 2)


def test_returns_are_left_as_they_are():
    out = apply_transform(PRICES, TRANSFORMS[0])
    pd.testing.assert_frame_equal(out, PRICES)
    assert out is not PRICES


@pytest.mark.parametrize("value, shown", [(0.0, "0"), (-37.63, "-37.63")])
@pytest.mark.parametrize("transform", TRANSFORMS[1:])
def test_a_price_that_is_not_positive_is_named(value, shown, transform):
    """A zero price used to leave an infinite return in the panel, and the
    estimation then failed with a message about the SVD; a negative one made
    the two days around it disappear."""
    prices = PRICES.copy()
    prices.iloc[2, 1] = value
    with pytest.raises(ValueError, match=rf"'P2' is {shown} on 2024-01-03 \(1 such value"):
        apply_transform(prices, transform)
    with pytest.raises(ValueError, match="need positive prices"):
        log_returns(prices)
    # Returns may be zero or negative: nothing is checked when none is taken.
    pd.testing.assert_frame_equal(apply_transform(prices, TRANSFORMS[0]), prices)


def test_an_unknown_transform_is_refused():
    with pytest.raises(ValueError, match="unknown transform"):
        apply_transform(PRICES, "Simple returns")


def test_a_file_is_read_by_date_whatever_the_order_of_its_rows(tmp_path):
    path = write(tmp_path, "date,A,B\n"
                           "2024-01-03,3.0,30.0\n"
                           "2024-01-01,1.0,10.0\n"
                           "not a date,9.0,90.0\n"
                           "2024-01-02,2.0,20.0\n")
    panel = load_panel(path)
    assert list(panel.index) == list(pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-03"]))
    assert list(panel["A"]) == [1.0, 2.0, 3.0]
    assert panel.index.name == "date"


def test_a_column_of_text_is_left_out(tmp_path):
    """Read as numbers, such a column is empty; it used to make every row
    incomplete, so that the file loaded as a panel of no observations."""
    path = write(tmp_path, "date,A,currency,B\n"
                           "2024-01-01,1.0,USD,10.0\n"
                           "2024-01-02,2.0,USD,20.0\n")
    panel = load_panel(path)
    assert list(panel.columns) == ["A", "B"]
    assert len(panel) == 2
    with pytest.raises(ValueError, match="at least two numeric series"):
        load_panel(write(tmp_path, "date,A,currency\n2024-01-01,1.0,USD\n2024-01-02,2.0,USD\n"))


def test_a_file_with_no_complete_row_says_so(tmp_path):
    path = write(tmp_path, "date,A,B\n2024-01-01,1.0,\n2024-01-02,2.0,\n2024-01-03,,\n"
                           "2024-01-04,,\n2024-01-05,,\n2024-01-08,,\n2024-01-09,,5.0\n")
    with pytest.raises(ValueError, match="no row has a date and a number for every series: A, B"):
        load_panel(path)


def test_gaps_of_up_to_three_rows_take_the_last_value(tmp_path):
    rows = ["date,A,B", "2024-01-01,1.0,10.0", "2024-01-02,,11.0", "2024-01-03,,12.0",
            "2024-01-04,,13.0", "2024-01-05,5.0,14.0", "2024-01-08,,15.0", "2024-01-09,,16.0",
            "2024-01-10,,17.0", "2024-01-11,,18.0", "2024-01-12,9.0,19.0"]
    panel = load_panel(write(tmp_path, "\n".join(rows) + "\n"))
    # Three missing values are filled with the one before; of four, the
    # fourth is not, and its row is dropped.
    assert list(panel["A"]) == [1.0, 1.0, 1.0, 1.0, 5.0, 5.0, 5.0, 5.0, 9.0]
    assert pd.Timestamp("2024-01-11") not in panel.index
    assert len(panel) == 9


def test_a_file_needs_a_date_and_two_series(tmp_path):
    with pytest.raises(ValueError, match="date column plus at least two series"):
        load_panel(write(tmp_path, "date,A\n2024-01-01,1.0\n"))


def test_the_bundled_panel_loads_whole():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    panel = load_panel(root / "data" / "sample_returns.csv")
    assert panel.shape == (1500, 6)
    assert list(panel.columns) == ["US_EQ", "EU_EQ", "JP_EQ", "GOLD", "OIL", "BTC"]
    assert panel.index[0] == pd.Timestamp("2019-01-02")
    assert panel.index.is_monotonic_increasing


def test_summary_statistics():
    stats = summary_stats(PRICES)
    assert list(stats.index) == ["P1", "P2"]
    assert list(stats.columns) == ["obs", "mean", "std", "min", "max", "skew", "kurtosis"]
    assert stats.loc["P1", "obs"] == 4
    assert stats.loc["P1", "mean"] == pytest.approx(100.625)
    assert stats.loc["P2", "min"] == 49.0 and stats.loc["P2", "max"] == 51.0
