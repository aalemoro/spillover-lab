"""Vector autoregression (VAR) estimation by equation-by-equation OLS.

This module keeps the econometrics deliberately transparent: everything is
plain NumPy so that each step of the Diebold-Yilmaz pipeline can be checked
against the original papers.

References
----------
Lutkepohl, H. (2005). New Introduction to Multiple Time Series Analysis.
Diebold, F.X. & Yilmaz, K. (2012). Better to give than to receive:
    Predictive directional measurement of volatility spillovers.
    International Journal of Forecasting, 28(1), 57-66.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class VARResult:
    """Container for a fitted VAR(p).

    Attributes
    ----------
    intercept : (N,) constant terms.
    coefs     : (p, N, N) stacked lag matrices A_1 ... A_p, where row i of
                A_k contains the coefficients of equation i on lag k.
    sigma     : (N, N) residual covariance matrix (degrees-of-freedom
                adjusted).
    residuals : (T - p, N) OLS residuals.
    nobs      : effective number of observations used in estimation.
    lags      : VAR order p.
    names     : variable names, in column order.
    """

    intercept: np.ndarray
    coefs: np.ndarray
    sigma: np.ndarray
    residuals: np.ndarray
    nobs: int
    lags: int
    names: list[str] = field(default_factory=list)

    @property
    def n_vars(self) -> int:
        return self.coefs.shape[1]

    def ma_coefficients(self, horizon: int) -> np.ndarray:
        """Wold moving-average matrices Theta_0 ... Theta_{horizon-1}.

        Computed with the standard recursion
            Theta_0 = I,
            Theta_h = sum_{j=1}^{min(h, p)} A_j Theta_{h-j}.

        Returns
        -------
        (horizon, N, N) array of MA coefficient matrices.
        """
        n = self.n_vars
        p = self.lags
        thetas = np.zeros((horizon, n, n))
        thetas[0] = np.eye(n)
        for h in range(1, horizon):
            acc = np.zeros((n, n))
            for j in range(1, min(h, p) + 1):
                acc += self.coefs[j - 1] @ thetas[h - j]
            thetas[h] = acc
        return thetas

    def is_stable(self) -> bool:
        """Check the eigenvalues of the companion matrix (all inside the
        unit circle for a stationary VAR)."""
        n, p = self.n_vars, self.lags
        companion = np.zeros((n * p, n * p))
        companion[:n, :] = np.hstack([self.coefs[k] for k in range(p)])
        if p > 1:
            companion[n:, : n * (p - 1)] = np.eye(n * (p - 1))
        return bool(np.max(np.abs(np.linalg.eigvals(companion))) < 1.0)


def require_finite(data: np.ndarray, names: list[str] | None = None) -> np.ndarray:
    """Return ``data`` unchanged, or name the first value that is missing or
    infinite. Least squares on such a value fails with a message about the
    SVD, or returns numbers that mean nothing."""
    bad = np.argwhere(~np.isfinite(data))
    if len(bad):
        row, col = (int(i) for i in bad[0])
        series = names[col] if names else f"column {col}"
        raise ValueError(
            f"the panel holds {len(bad)} value(s) that are missing or infinite, "
            f"the first in row {row} of {series!r}: remove or fill them before estimating"
        )
    return data


def fit_var(data: np.ndarray, lags: int, names: list[str] | None = None) -> VARResult:
    """Fit a VAR(p) with a constant by multivariate least squares.

    Parameters
    ----------
    data : (T, N) array of observations (rows = time).
    lags : VAR order p >= 1.
    names : optional list of N variable names.
    """
    data = np.asarray(data, dtype=float)
    if data.ndim != 2:
        raise ValueError("data must be a 2-D array of shape (T, N)")
    t_obs, n = data.shape
    require_finite(data, list(names) if names else None)
    if lags < 1:
        raise ValueError("lags must be >= 1")
    if t_obs <= n * lags + 1:
        raise ValueError(
            f"not enough observations (T={t_obs}) for a VAR({lags}) in {n} variables"
        )

    # Design matrix: [1, y_{t-1}', ..., y_{t-p}'] for t = p .. T-1
    rows = t_obs - lags
    x = np.ones((rows, 1 + n * lags))
    for k in range(1, lags + 1):
        x[:, 1 + (k - 1) * n : 1 + k * n] = data[lags - k : t_obs - k, :]
    y = data[lags:, :]

    beta, *_ = np.linalg.lstsq(x, y, rcond=None)  # (1 + N p, N)
    resid = y - x @ beta

    dof = rows - (1 + n * lags)
    if dof <= 0:
        raise ValueError("insufficient degrees of freedom after fitting")
    sigma = (resid.T @ resid) / dof

    intercept = beta[0, :]
    coefs = np.zeros((lags, n, n))
    for k in range(lags):
        # beta rows for lag k+1 hold, per column-equation, the coefficients:
        # equation i (column i of beta) on regressor block of lag k.
        coefs[k] = beta[1 + k * n : 1 + (k + 1) * n, :].T

    return VARResult(
        intercept=intercept,
        coefs=coefs,
        sigma=sigma,
        residuals=resid,
        nobs=rows,
        lags=lags,
        names=list(names) if names else [f"y{i}" for i in range(n)],
    )
