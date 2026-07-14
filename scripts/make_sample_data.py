"""Generate the bundled demo dataset (data/sample_returns.csv).

The file is SIMULATED -- it is not market data. Six daily return series are
drawn from a factor model whose common-factor loadings rise sharply inside a
"crisis" window, so the rolling total connectedness index visibly spikes.
The series are named after the kind of assets a real study would use; run
scripts/fetch_data.py on your own machine to build a genuine dataset.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)
NAMES = ["US_EQ", "EU_EQ", "JP_EQ", "GOLD", "OIL", "BTC"]
T = 1500  # ~6 trading years

# Idiosyncratic vol (daily %, roughly realistic orders of magnitude)
IDIO = np.array([0.80, 0.90, 1.00, 0.70, 1.60, 3.20])
# Loadings on a single global factor in calm times ...
CALM = np.array([0.55, 0.50, 0.42, 0.08, 0.22, 0.28])
# ... and during the crisis window (correlations tighten across the board)
CRISIS = np.array([1.6, 1.7, 1.5, 0.60, 1.30, 1.90])

crisis_start, crisis_end = 700, 900


def simulate() -> pd.DataFrame:
    factor = RNG.standard_normal(T)
    # persistent factor volatility so rolling windows evolve smoothly
    fvol = np.ones(T)
    for t in range(1, T):
        fvol[t] = 0.97 * fvol[t - 1] + 0.03 + 0.10 * abs(RNG.standard_normal())
    factor *= fvol

    load = np.tile(CALM, (T, 1))
    ramp_in = np.linspace(0, 1, 60)
    ramp_out = np.linspace(1, 0, 120)
    for i, w in enumerate(ramp_in):
        load[crisis_start - 60 + i] = CALM + w * (CRISIS - CALM)
    load[crisis_start:crisis_end] = CRISIS
    for i, w in enumerate(ramp_out):
        load[crisis_end + i] = CALM + w * (CRISIS - CALM)

    eps = RNG.standard_normal((T, len(NAMES))) * IDIO
    rets = load * factor[:, None] + eps

    # mild own-lag dependence so a VAR has something to fit
    for j in range(len(NAMES)):
        for t in range(1, T):
            rets[t, j] += 0.05 * rets[t - 1, j]

    dates = pd.bdate_range("2019-01-02", periods=T)
    return pd.DataFrame(np.round(rets, 4), index=dates, columns=NAMES)


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "data" / "sample_returns.csv"
    df = simulate()
    df.to_csv(out, index_label="date")
    print(f"wrote {out}  shape={df.shape}")
