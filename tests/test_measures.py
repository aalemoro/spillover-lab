"""The generalized variance decomposition and the Diebold-Yilmaz measures,
on cases whose answer is known in closed form."""

import numpy as np
import pandas as pd
import pytest

from spilloverlab.core.connectedness import (
    MARGINS, ConnectednessResult, connectedness, generalized_fevd,
    rolling_connectedness,
)
from spilloverlab.core.var_model import VARResult


def var_with(coefs, sigma):
    coefs = np.asarray(coefs, dtype=float)
    if coefs.ndim == 2:
        coefs = coefs[None]
    n = coefs.shape[1]
    return VARResult(intercept=np.zeros(n), coefs=coefs, sigma=np.asarray(sigma, dtype=float),
                     residuals=np.zeros((1, n)), nobs=1, lags=len(coefs))


def panel(t=800, names=("AAPL", "MSFT", "DDOG"), seed=0):
    rng = np.random.default_rng(seed)
    x = rng.standard_normal((t, len(names)))
    x[:, 1] += 0.8 * x[:, 0]
    for i in range(1, t):
        x[i, 2] += 0.5 * x[i - 1, 0]
    return pd.DataFrame(x, index=pd.bdate_range("2024-01-01", periods=t), columns=list(names))


# --- the decomposition -------------------------------------------------------

@pytest.mark.parametrize("rho", [0.0, 0.3, -0.8])
@pytest.mark.parametrize("horizon", [1, 10])
def test_without_dynamics_the_share_is_the_squared_correlation(rho, horizon):
    """With no lagged dependence the forecast error is the shock itself, and
    the generalized share of j in i is rho squared, whatever the variances.
    After normalizing the row: rho^2 / (1 + rho^2)."""
    sd = np.array([1.0, 3.0])
    sigma = np.array([[1.0, rho], [rho, 1.0]]) * np.outer(sd, sd)
    fevd = generalized_fevd(var_with(np.zeros((2, 2)), sigma), horizon)
    share = rho ** 2 / (1 + rho ** 2)
    assert np.allclose(fevd, [[1 - share, share], [share, 1 - share]])
    result = ConnectednessResult(fevd=fevd, names=["A", "B"], horizon=horizon, lags=1)
    assert result.total == pytest.approx(100 * share)


def test_with_uncorrelated_shocks_it_is_the_orthogonal_decomposition():
    """A diagonal covariance leaves nothing to choose between the generalized
    and the Cholesky decomposition, and the latter is computed here directly
    from the moving-average matrices."""
    a = np.array([[0.5, 0.3, 0.0], [0.1, 0.4, 0.2], [0.0, -0.3, 0.6]])
    variances = np.array([1.0, 4.0, 0.25])
    var = var_with(a, np.diag(variances))
    horizon = 12
    thetas = var.ma_coefficients(horizon)
    contributions = (thetas ** 2 * variances).sum(axis=0)       # (i, j)
    expected = contributions / contributions.sum(axis=1, keepdims=True)
    assert np.allclose(generalized_fevd(var, horizon), expected)


def test_one_step_ahead_only_the_covariance_matters():
    a = np.array([[0.5, 0.4], [0.3, 0.2]])
    sigma = np.array([[2.0, 0.6], [0.6, 1.0]])
    rho2 = 0.6 ** 2 / 2.0
    expected = np.array([[1.0, rho2], [rho2, 1.0]]) / (1 + rho2)
    assert np.allclose(generalized_fevd(var_with(a, sigma), 1), expected)
    assert not np.allclose(generalized_fevd(var_with(a, sigma), 2), expected)


def test_a_one_way_link_moves_variance_one_way():
    """B drives A with a lag and nothing drives B: all of B's variance is its
    own, and A's share from B grows with the horizon."""
    a = np.array([[0.5, 0.6], [0.0, 0.5]])
    shares = [generalized_fevd(var_with(a, np.eye(2)), h) for h in (1, 2, 5, 20)]
    for fevd in shares:
        assert np.allclose(fevd[1], [0.0, 1.0])
    from_b = [fevd[0, 1] for fevd in shares]
    assert from_b[0] == 0.0
    assert from_b == sorted(from_b) and from_b[-1] > 0.3


def test_the_order_of_the_series_does_not_matter():
    """What the generalized decomposition is for: the table of a reordered
    panel is the same table, reordered."""
    data = panel()
    order = ["DDOG", "AAPL", "MSFT"]
    first = connectedness(data, lags=2, horizon=10)
    second = connectedness(data[order], lags=2, horizon=10)
    assert second.names == order
    assert second.total == pytest.approx(first.total)
    reordered = first.table().loc[order + ["TO", "NET"], order + ["FROM"]]
    pd.testing.assert_frame_equal(second.table(), reordered, check_exact=False, rtol=1e-9)


def test_the_horizon_must_be_positive():
    with pytest.raises(ValueError, match="horizon must be >= 1"):
        generalized_fevd(var_with(np.zeros((2, 2)), np.eye(2)), 0)


# --- the table ----------------------------------------------------------------

FEVD = np.array([[0.70, 0.20, 0.10],
                 [0.05, 0.80, 0.15],
                 [0.30, 0.10, 0.60]])


def test_measures_of_a_decomposition_written_by_hand():
    res = ConnectednessResult(fevd=FEVD, names=["A", "B", "C"], horizon=10, lags=2)
    assert np.allclose(res.from_others, [30, 20, 40])
    assert np.allclose(res.to_others, [35, 30, 25])
    assert np.allclose(res.net, [5, 10, -15])
    assert res.total == pytest.approx(30.0)
    # Net flow from the row series to the column series.
    assert np.allclose(res.net_pairwise, [[0, -15, 20], [15, 0, -5], [-20, 5, 0]])
    assert np.allclose(res.net_pairwise.sum(axis=1), res.net)


def test_the_table_and_its_margins():
    table = ConnectednessResult(fevd=FEVD, names=["A", "B", "C"], horizon=10, lags=2).table()
    assert list(table.index) == ["A", "B", "C", "TO", "NET"]
    assert list(table.columns) == ["A", "B", "C", "FROM"]
    assert np.allclose(table.loc[["A", "B", "C"], ["A", "B", "C"]], 100 * FEVD)
    assert np.allclose(table.loc[["A", "B", "C"], "FROM"], [30, 20, 40])
    assert np.allclose(table.loc["TO", ["A", "B", "C"]], [35, 30, 25])
    assert np.allclose(table.loc["NET", ["A", "B", "C"]], [5, 10, -15])
    assert table.loc["TO", "FROM"] == pytest.approx(30.0)      # the total index
    assert np.isnan(table.loc["NET", "FROM"])


@pytest.mark.parametrize("margin", MARGINS)
def test_a_series_named_like_a_margin_is_refused(margin):
    """NET is a ticker. Before this check the row of such a series was
    overwritten by the margin (NET, TO) or the table could not be built
    (FROM), with no word about why."""
    data = panel(names=("AAPL", margin, "DDOG"))
    with pytest.raises(ValueError, match=f"named '{margin}'.*rename that column"):
        connectedness(data)
    with pytest.raises(ValueError, match=f"named '{margin}'"):
        rolling_connectedness(data, window=200)
    with pytest.raises(ValueError, match=f"named '{margin}'"):
        ConnectednessResult(fevd=FEVD, names=["AAPL", margin, "DDOG"], horizon=10, lags=2).table()


def test_two_series_with_one_name_are_refused():
    data = panel()
    data.columns = ["AAPL", "AAPL", "DDOG"]
    with pytest.raises(ValueError, match="2 series are named 'AAPL'"):
        connectedness(data)
    with pytest.raises(ValueError, match="2 series are named 'AAPL'"):
        rolling_connectedness(data, window=200)


def test_names_that_only_resemble_a_margin_are_fine():
    data = panel(names=("net", "TO_US", "FROMAGE"))
    table = connectedness(data).table()
    assert list(table.index) == ["net", "TO_US", "FROMAGE", "TO", "NET"]


# --- rolling windows ----------------------------------------------------------

def test_each_row_is_the_measure_of_the_window_that_ends_there():
    data = panel(t=300)
    roll = rolling_connectedness(data, window=120, lags=2, horizon=10, step=45)
    assert list(roll.index) == [data.index[119], data.index[164], data.index[209], data.index[254], data.index[299]]
    assert roll.index.name == "window_end"
    assert list(roll.columns) == ["total", "net_AAPL", "net_MSFT", "net_DDOG"]
    for end in (120, 165, 300):
        alone = connectedness(data.iloc[end - 120:end], lags=2, horizon=10)
        row = roll.loc[data.index[end - 1]]
        assert row["total"] == pytest.approx(alone.total)
        assert np.allclose(row[["net_AAPL", "net_MSFT", "net_DDOG"]], alone.net)


def test_the_window_must_be_shorter_than_the_sample():
    data = panel(t=100)
    with pytest.raises(ValueError, match="window must be shorter than the sample"):
        rolling_connectedness(data, window=100)
    assert len(rolling_connectedness(data, window=99, lags=1, horizon=5)) == 2


def test_a_missing_value_is_named_once_not_skipped_window_by_window():
    data = panel(t=300)
    data.iloc[150, 2] = np.nan
    with pytest.raises(ValueError, match="row 150 of 'DDOG'"):
        rolling_connectedness(data, window=100)
    with pytest.raises(ValueError, match="row 150 of 'DDOG'"):
        connectedness(data)
