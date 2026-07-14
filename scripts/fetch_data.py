"""Build a real panel of daily log returns from Yahoo Finance.

The bundled data/sample_returns.csv is simulated. Use this script on your own
machine to create a genuine dataset in the exact format the app expects.

Requires:  pip install yfinance

Examples
--------
# default global panel (S&P 500, EURO STOXX 50, Nikkei, gold, WTI, Bitcoin)
python scripts/fetch_data.py

# your own tickers and window
python scripts/fetch_data.py --tickers ^GSPC ^FTSE ^N225 GC=F CL=F BTC-USD \
    --start 2015-01-01 --out data/my_panel.csv
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_TICKERS = {
    "^GSPC": "US_EQ",      # S&P 500
    "^STOXX50E": "EU_EQ",  # EURO STOXX 50
    "^N225": "JP_EQ",      # Nikkei 225
    "GC=F": "GOLD",        # COMEX gold front future
    "CL=F": "OIL",         # WTI crude front future
    "BTC-USD": "BTC",      # Bitcoin
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tickers", nargs="+", default=list(DEFAULT_TICKERS))
    parser.add_argument("--start", default="2016-01-01")
    parser.add_argument("--end", default=None)
    parser.add_argument("--out", default="data/returns.csv")
    args = parser.parse_args()

    try:
        import yfinance as yf
    except ImportError:
        raise SystemExit("yfinance is required:  pip install yfinance")

    print(f"Downloading {len(args.tickers)} series from {args.start} \u2026")
    px = yf.download(args.tickers, start=args.start, end=args.end,
                     auto_adjust=True, progress=False)["Close"]
    if isinstance(px, pd.Series):
        raise SystemExit("need at least two tickers")

    px = px.rename(columns=DEFAULT_TICKERS)
    px = px.ffill(limit=3).dropna()
    rets = (100.0 * np.log(px / px.shift(1))).dropna().round(4)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rets.to_csv(out, index_label="date")
    print(f"Wrote {out}  ({rets.shape[0]} obs \u00d7 {rets.shape[1]} series). "
          f'Load it in SpilloverLab with transform "None".')


if __name__ == "__main__":
    main()
