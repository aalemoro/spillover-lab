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
    - keeps only numeric columns
    - forward-fills isolated gaps, then drops rows that are still incomplete
    """
    df = pd.read_csv(path)
    if df.shape[1] < 3:
        raise ValueError("need a date column plus at least two series")
    date_col = df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df = df.dropna(subset=[date_col]).set_index(date_col).sort_index()
    df = df.apply(pd.to_numeric, errors="coerce")
    df = df.ffill(limit=3).dropna()
    if df.shape[1] < 2:
        raise ValueError("need at least two numeric series to measure spillovers")
    return df


def apply_transform(df: pd.DataFrame, transform: str) -> pd.DataFrame:
    """Apply one of TRANSFORMS to the loaded panel."""
    if transform == TRANSFORMS[0]:
        return df.copy()
    if transform == TRANSFORMS[1]:
        out = 100.0 * np.log(df / df.shift(1))
        return out.dropna()
    if transform == TRANSFORMS[2]:
        base = 100.0 * np.log(df / df.shift(1))
        return base.abs().dropna()
    if transform == TRANSFORMS[3]:
        base = 100.0 * np.log(df / df.shift(1))
        return (base ** 2).dropna()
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
