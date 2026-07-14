"""Tests for the VAR / GFEVD / Diebold-Yilmaz pipeline.

Run with:  pytest
"""

import numpy as np
import pandas as pd
import pytest

from spilloverlab.core.connectedness import (
    connectedness, generalized_fevd, rolling_connectedness,
)
from spilloverlab.core.datatools import apply_transform, TRANSFORMS
from spilloverlab.core.var_model import fit_var

RNG = np.random.default_rng(7)


def make_panel(t=600, rho=0.4):
    """Two-variable VAR(1) with known cross-dependence."""
    a = np.array([[0.5, rho], [0.0, 0.5]])
    y = np.zeros((t, 2))
    eps = RNG.standard_normal((t, 2))
    for i in range(1, t):
        y[i] = a @ y[i - 1] + eps[i]
    idx = pd.bdate_range("2020-01-01", periods=t)
    return pd.DataFrame(y, index=idx, columns=["A", "B"])


def test_var_recovers_coefficients():
    df = make_panel(t=5000)
    var = fit_var(df.to_numpy(), lags=1, names=list(df.columns))
    assert var.is_stable()
    est = var.coefs[0]
    assert np.allclose(est, [[0.5, 0.4], [0.0, 0.5]], atol=0.06)


def test_fevd_rows_sum_to_one():
    df = make_panel()
    var = fit_var(df.to_numpy(), lags=1)
    fevd = generalized_fevd(var, horizon=10)
    assert np.allclose(fevd.sum(axis=1), 1.0)
    assert (fevd >= 0).all()


def test_direction_of_spillover():
    """In y_A(t) = 0.5 A + rho B + e: shocks to B drive A, not vice versa,
    so B must be the net transmitter."""
    df = make_panel(t=4000, rho=0.6)
    res = connectedness(df, lags=1, horizon=10)
    i_a, i_b = res.names.index("A"), res.names.index("B")
    assert res.net[i_b] > 0 > res.net[i_a]


def test_net_sums_to_zero_and_total_in_range():
    df = make_panel()
    res = connectedness(df, lags=2, horizon=10)
    assert abs(res.net.sum()) < 1e-8
    assert 0.0 <= res.total <= 100.0


def test_independent_series_have_low_connectedness():
    t = 3000
    idx = pd.bdate_range("2018-01-01", periods=t)
    df = pd.DataFrame(RNG.standard_normal((t, 3)), index=idx,
                      columns=["X", "Y", "Z"])
    res = connectedness(df, lags=1, horizon=10)
    assert res.total < 10.0


def test_table_shape_and_index():
    df = make_panel()
    tbl = connectedness(df, lags=1, horizon=5).table()
    assert list(tbl.columns) == ["A", "B", "FROM"]
    assert list(tbl.index) == ["A", "B", "TO", "NET"]


def test_rolling_output():
    df = make_panel(t=500)
    roll = rolling_connectedness(df, window=200, lags=1, horizon=5, step=20)
    assert not roll.empty
    assert {"total", "net_A", "net_B"} <= set(roll.columns)
    assert roll["total"].between(0, 100).all()


def test_transforms():
    px = pd.DataFrame(
        {"P1": [100, 101, 102.5], "P2": [50, 49, 49.5]},
        index=pd.bdate_range("2024-01-01", periods=3),
    )
    r = apply_transform(px, TRANSFORMS[1])
    assert r.shape == (2, 2)
    assert np.isclose(r.iloc[0, 0], 100 * np.log(101 / 100))
    with pytest.raises(ValueError):
        apply_transform(px, "not-a-transform")
