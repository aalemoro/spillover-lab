"""The VAR estimator on processes whose coefficients are known."""

import numpy as np
import pytest

from spilloverlab.core.var_model import VARResult, fit_var

A1 = np.array([[0.40, 0.20, 0.00],
               [0.00, 0.30, -0.25],
               [0.10, 0.00, 0.20]])
A2 = np.array([[0.10, 0.00, 0.15],
               [-0.20, 0.10, 0.00],
               [0.00, 0.05, 0.10]])
INTERCEPT = np.array([1.0, -2.0, 0.5])


def simulate(t, seed=3):
    """t observations of the VAR(2) above, after 200 that are thrown away."""
    rng = np.random.default_rng(seed)
    y = np.zeros((t + 200, 3))
    for i in range(2, len(y)):
        y[i] = INTERCEPT + A1 @ y[i - 1] + A2 @ y[i - 2] + rng.standard_normal(3)
    return y[200:]


def companion(var):
    n, p = var.n_vars, var.lags
    top = np.hstack(list(var.coefs))
    return np.vstack([top, np.eye(n * (p - 1), n * p)])


def test_two_lags_and_an_intercept_are_recovered_in_their_places():
    """Row i of a lag matrix is equation i, and the second lag does not end
    up where the first belongs: A1 and A2 are not symmetric, so a transposed
    or swapped estimate is far from the truth."""
    var = fit_var(simulate(60_000), lags=2)
    assert np.allclose(var.coefs[0], A1, atol=0.02)
    assert np.allclose(var.coefs[1], A2, atol=0.02)
    assert np.allclose(var.intercept, INTERCEPT, atol=0.05)
    assert not np.allclose(var.coefs[0], A1.T, atol=0.1)
    assert not np.allclose(var.coefs[0], A2, atol=0.1)
    assert var.lags == 2 and var.n_vars == 3


def test_residuals_are_those_of_least_squares():
    y = simulate(500)
    var = fit_var(y, lags=2)
    # Orthogonal to the constant and to every lagged value.
    assert np.allclose(var.residuals.mean(axis=0), 0.0, atol=1e-9)
    for lag in (1, 2):
        lagged = y[2 - lag:len(y) - lag]
        assert np.allclose(lagged.T @ var.residuals, 0.0, atol=1e-6)
    # They are what the fitted equations leave over.
    fitted = var.intercept + y[1:-1] @ var.coefs[0].T + y[:-2] @ var.coefs[1].T
    assert np.allclose(y[2:] - fitted, var.residuals)


def test_the_covariance_is_adjusted_for_the_coefficients_of_an_equation():
    y = simulate(300)
    var = fit_var(y, lags=2)
    rows = len(y) - 2
    assert var.nobs == rows
    assert np.allclose(var.sigma, var.residuals.T @ var.residuals / (rows - 7))
    assert np.allclose(var.sigma, var.sigma.T)


def test_moving_average_matrices_are_powers_of_the_companion_matrix():
    var = fit_var(simulate(2_000), lags=2)
    thetas = var.ma_coefficients(8)
    assert thetas.shape == (8, 3, 3)
    assert np.allclose(thetas[0], np.eye(3))
    power = np.eye(6)
    for h in range(8):
        assert np.allclose(thetas[h], power[:3, :3])
        power = power @ companion(var)


def test_stability_follows_the_largest_root():
    def var_with(a):
        a = np.atleast_2d(a).astype(float)
        return VARResult(intercept=np.zeros(len(a)), coefs=a[None], sigma=np.eye(len(a)),
                         residuals=np.zeros((1, len(a))), nobs=1, lags=1)

    assert var_with([[0.5, 0.4], [0.0, 0.5]]).is_stable()
    assert not var_with([[1.02, 0.0], [0.0, 0.5]]).is_stable()
    assert not var_with([[1.0]]).is_stable()
    assert fit_var(simulate(2_000), lags=2).is_stable()


def test_names_default_to_positions():
    y = simulate(100)
    assert fit_var(y, lags=1).names == ["y0", "y1", "y2"]
    assert fit_var(y, lags=1, names=["a", "b", "c"]).names == ["a", "b", "c"]


@pytest.mark.parametrize("value", [np.nan, np.inf, -np.inf])
def test_a_missing_or_infinite_value_is_named(value):
    y = simulate(100)
    y[10, 1] = value
    with pytest.raises(ValueError, match=r"1 value\(s\) that are missing or infinite.*row 10 of 'b'"):
        fit_var(y, lags=1, names=["a", "b", "c"])
    with pytest.raises(ValueError, match="row 10 of 'column 1'"):
        fit_var(y, lags=1)


def test_what_cannot_be_estimated_is_refused():
    y = simulate(100)
    with pytest.raises(ValueError, match="2-D"):
        fit_var(y[:, 0], lags=1)
    with pytest.raises(ValueError, match="lags must be >= 1"):
        fit_var(y, lags=0)
    with pytest.raises(ValueError, match="not enough observations"):
        fit_var(y[:7], lags=2)
