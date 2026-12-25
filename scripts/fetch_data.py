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


def trading_days(px: pd.DataFrame) -> tuple[pd.DataFrame, pd.DatetimeIndex]:
    """The rows on which more than half of the series have a price, and the
    days of the rows that were left out.

    Bitcoin trades every day and exchanges do not. Kept in, every Saturday
    and Sunday would be a row where one series moves and all the others,
    filled with Friday's close, return exactly zero: two observations in
    seven that say the markets have nothing to do with each other.
    """
    traded = px.notna().sum(axis=1) * 2 > px.shape[1]
    return px[traded], px.index[~traded]


def to_returns(px: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Daily log returns in percent, and the rows of ``px`` that hold a price
    that is zero or negative.

    There is no log return into or out of such a price (the front WTI future
    settled at -37.63 on 20 April 2020), so the days around it are left out
    of the returns; the second value is there for the caller to say so.
    """
    not_positive = px[(px <= 0).any(axis=1)]
    positive = px.where(px > 0)
    rets = (100.0 * np.log(positive / positive.shift(1))).dropna().round(4)
    return rets, not_positive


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
    px, closed = trading_days(px)
    if len(closed):
        print(f"Left out {len(closed)} days on which at most half of the series had a "
              "price (weekends, when a series that trades every day sits beside "
              "ones that do not).")
    # A market closed while most others trade keeps its last price for up to
    # three days, which gives it a return of zero on those days.
    px = px.ffill(limit=3).dropna()
    rets, not_positive = to_returns(px)
    for day, row in not_positive.iterrows():
        for name, price in row[row <= 0].items():
            print(f"{name} was {price:g} on {day.date()}: no log return exists into "
                  "or out of that price, so the days around it are left out.")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rets.to_csv(out, index_label="date")
    print(f"Wrote {out}  ({rets.shape[0]} obs \u00d7 {rets.shape[1]} series). "
          f'Load it in SpilloverLab with transform "None".')


if __name__ == "__main__":
    main()
