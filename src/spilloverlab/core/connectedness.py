"""Diebold-Yilmaz connectedness measures from a generalized FEVD.

Pipeline
--------
1. Fit a VAR(p) on the return / volatility panel.
2. Compute the H-step generalized forecast-error variance decomposition
   (GFEVD) of Koop, Pesaran & Potter (1996) and Pesaran & Shin (1998),
   which is invariant to variable ordering.
3. Row-normalize and read off the Diebold-Yilmaz (2012, 2014) measures:
   pairwise directional, total directional TO / FROM, NET, and the total
   connectedness (spillover) index.

References
----------
Koop, G., Pesaran, M.H., Potter, S.M. (1996). Impulse response analysis in
    nonlinear multivariate models. Journal of Econometrics 74, 119-147.
Pesaran, M.H., Shin, Y. (1998). Generalized impulse response analysis in
    linear multivariate models. Economics Letters 58, 17-29.
Diebold, F.X., Yilmaz, K. (2012). Better to give than to receive.
    International Journal of Forecasting 28, 57-66.
Diebold, F.X., Yilmaz, K. (2014). On the network topology of variance
    decompositions. Journal of Econometrics 182, 119-134.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .var_model import VARResult, fit_var, require_finite

# Labels of the margins of the connectedness table. A series cannot carry one
# of them: its row or column would be overwritten by the margin.
MARGINS = ("FROM", "TO", "NET")


def check_names(names) -> list[str]:
    """Return the series names as a list, or say why they cannot be used.

    The table and the rolling output are labelled by series name, so a name
    that is also a margin of the table (``NET`` is a ticker, for one), or a
    name used twice, would silently replace another row or column.
    """
    names = list(names)
    for name in names:
        if str(name) in MARGINS:
            raise ValueError(
                f"a series is named {str(name)!r}, which is also a margin of the "
                f"connectedness table ({', '.join(MARGINS)}): rename that column"
            )
    for name in names:
        if names.count(name) > 1:
            raise ValueError(
                f"{names.count(name)} series are named {str(name)!r}: "
                "give each column a name of its own"
            )
    return names


def generalized_fevd(var: VARResult, horizon: int) -> np.ndarray:
    """H-step generalized FEVD, row-normalized to sum to one.

    Element (i, j) measures the share of the H-step forecast-error variance
    of variable i attributable to shocks in variable j.
    """
    if horizon < 1:
        raise ValueError("horizon must be >= 1")
    sigma = var.sigma
    n = var.n_vars
    thetas = var.ma_coefficients(horizon)  # (H, N, N)

    diag_sigma = np.diag(sigma).copy()
    diag_sigma[diag_sigma <= 0] = np.finfo(float).eps

    # numerator_{ij} = sigma_jj^{-1} * sum_h ( (Theta_h Sigma)_{ij} )^2
    num = np.zeros((n, n))
    den = np.zeros(n)
    for h in range(horizon):
        ts = thetas[h] @ sigma                    # (N, N)
        num += (ts ** 2) / diag_sigma[None, :]    # divide column j by sigma_jj
        den += np.einsum("ij,jk,ik->i", thetas[h], sigma, thetas[h])

    fevd = num / den[:, None]
    # Generalized shocks are correlated, so rows need not sum to 1: normalize.
    fevd = fevd / fevd.sum(axis=1, keepdims=True)
    return fevd


@dataclass
class ConnectednessResult:
    """All Diebold-Yilmaz measures for one estimation window."""

    fevd: np.ndarray          # (N, N) row-normalized GFEVD (shares, sum to 1)
    names: list[str]
    horizon: int
    lags: int

    @property
    def n(self) -> int:
        return len(self.names)

    @property
    def pairwise(self) -> np.ndarray:
        """Pairwise directional connectedness C_{i<-j} in percent."""
        return self.fevd * 100.0

    @property
    def from_others(self) -> np.ndarray:
        """Total directional connectedness FROM others to i (percent)."""
        off = self.pairwise.copy()
        np.fill_diagonal(off, 0.0)
        return off.sum(axis=1)

    @property
    def to_others(self) -> np.ndarray:
        """Total directional connectedness FROM i TO others (percent)."""
        off = self.pairwise.copy()
        np.fill_diagonal(off, 0.0)
        return off.sum(axis=0)

    @property
    def net(self) -> np.ndarray:
        """Net directional connectedness: TO minus FROM (percent)."""
        return self.to_others - self.from_others

    @property
    def net_pairwise(self) -> np.ndarray:
        """Net pairwise matrix: element (i, j) = C_{j<-i} - C_{i<-j}."""
        return self.pairwise.T - self.pairwise

    @property
    def total(self) -> float:
        """Total connectedness (spillover) index, in percent of the grand
        total forecast-error variance -- Diebold-Yilmaz (2012), eq. (3)."""
        off = self.fevd.copy()
        np.fill_diagonal(off, 0.0)
        return float(off.sum() / self.n * 100.0)

    def table(self) -> pd.DataFrame:
        """The classic DY connectedness table.

        Rows: effect on variable i; columns: shock origin j.
        Extra column 'FROM' and extra rows 'TO' / 'NET'; the bottom-right
        cell of 'TO' holds the total connectedness index.
        """
        check_names(self.names)
        pw = self.pairwise
        df = pd.DataFrame(pw, index=self.names, columns=self.names)
        df["FROM"] = self.from_others
        to_row = np.append(self.to_others, self.total)
        net_row = np.append(self.net, np.nan)
        df.loc["TO"] = to_row
        df.loc["NET"] = net_row
        return df


def connectedness(
    data: pd.DataFrame,
    lags: int = 2,
    horizon: int = 10,
) -> ConnectednessResult:
    """Full-sample Diebold-Yilmaz connectedness for a (T, N) panel."""
    names = check_names(data.columns)
    values = np.asarray(data, dtype=float)
    var = fit_var(values, lags=lags, names=names)
    fevd = generalized_fevd(var, horizon=horizon)
    return ConnectednessResult(fevd=fevd, names=names, horizon=horizon, lags=lags)


def rolling_connectedness(
    data: pd.DataFrame,
    window: int = 200,
    lags: int = 2,
    horizon: int = 10,
    step: int = 1,
) -> pd.DataFrame:
    """Rolling-window connectedness.

    Returns a DataFrame indexed by the window's end date containing the
    total index and, for each variable, its NET directional connectedness.
    Windows in which the VAR cannot be estimated are skipped.
    """
    if window >= len(data):
        raise ValueError("window must be shorter than the sample")
    names = check_names(data.columns)
    records: list[dict] = []
    index: list = []
    values = require_finite(np.asarray(data, dtype=float), names)

    for end in range(window, len(data) + 1, step):
        chunk = values[end - window : end]
        try:
            var = fit_var(chunk, lags=lags, names=names)
            fevd = generalized_fevd(var, horizon=horizon)
        except (np.linalg.LinAlgError, ValueError):
            continue
        res = ConnectednessResult(fevd=fevd, names=names, horizon=horizon, lags=lags)
        row = {"total": res.total}
        for i, name in enumerate(names):
            row[f"net_{name}"] = res.net[i]
        records.append(row)
        index.append(data.index[end - 1])

    return pd.DataFrame(records, index=pd.Index(index, name="window_end"))
