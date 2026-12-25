"""Loading and transforming panels of prices or returns.

The app accepts a plain CSV with a date column followed by one column per
asset. Everything else (frequency, tickers, source) is up to the user, which
keeps the tool agnostic to data vendors.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

TRANSFORMS = (
    "None (data are already returns)",
    "Log returns (%) from prices",
    "Absolute returns |r| (volatility proxy)",
    "Squared returns r\u00b2 (volatility proxy)",
)


def load_panel(path: str | Path) -> pd.DataFrame:
    """Read a CSV whose first column is a date index.

    - parses the first column as dates and sets it as the index
    - keeps only numeric columns: a column with no number in it is left out
    - fills gaps of up to three rows with the last value, then drops the rows
      that are still incomplete
    """
    df = pd.read_csv(path)
    if df.shape[1] < 3:
        raise ValueError("need a date column plus at least two series")
    date_col = df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df = df.dropna(subset=[date_col]).set_index(date_col).sort_index()
    df = df.apply(pd.to_numeric, errors="coerce")
    # A column of text is all gaps once read as numbers. Left in, it would
    # make every row incomplete and the panel empty.
    df = df.dropna(axis=1, how="all")
    if df.shape[1] < 2:
        raise ValueError("need at least two numeric series to measure spillovers")
    df = df.ffill(limit=3).dropna()
    if df.empty:
        raise ValueError(
            "no row has a date and a number for every series: "
            + ", ".join(str(c) for c in df.columns)
        )
    return df


def log_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Log returns in percent. Prices must be positive: the logarithm of a
    ratio with a zero or negative price is infinite or undefined, and dropping
    those days would remove the largest moves without a word (the front WTI
    future settled below zero on 20 April 2020)."""
    bad = prices <= 0
    if bad.to_numpy().any():
        series = bad.any()[bad.any()].index[0]
        when = bad.index[bad[series]][0]
        day = when.date() if isinstance(when, pd.Timestamp) else when
        raise ValueError(
            f"log returns need positive prices: {series!r} is "
            f"{prices.at[when, series]:g} on {day} "
            f"({int(bad.to_numpy().sum())} such value(s) in the panel). Remove those rows "
            "or that series; if the file already holds returns, choose \"None\""
        )
    return 100.0 * np.log(prices / prices.shift(1))


def apply_transform(df: pd.DataFrame, transform: str) -> pd.DataFrame:
    """Apply one of TRANSFORMS to the loaded panel."""
    if transform == TRANSFORMS[0]:
        return df.copy()
    if transform == TRANSFORMS[1]:
        return log_returns(df).dropna()
    if transform == TRANSFORMS[2]:
        return log_returns(df).abs().dropna()
    if transform == TRANSFORMS[3]:
        return (log_returns(df) ** 2).dropna()
    raise ValueError(f"unknown transform: {transform!r}")


def summary_stats(df: pd.DataFrame) -> pd.DataFrame:
    """Descriptive statistics table for the panel used in estimation."""
    stats = pd.DataFrame(
        {
            "obs": df.count(),
            "mean": df.mean(),
            "std": df.std(),
            "min": df.min(),
            "max": df.max(),
            "skew": df.skew(),
            "kurtosis": df.kurtosis(),
        }
    )
    return stats.round(3)
