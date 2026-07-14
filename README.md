<p align="center">
  <img src="assets/logo_160.png" alt="SpilloverLab logo" width="120"/>
</p>

<h1 align="center">SpilloverLab</h1>

<p align="center">
  A desktop toolkit for measuring <b>volatility spillovers and connectedness</b> across financial markets,<br/>
  built on the Diebold&ndash;Yilmaz framework.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10%2B-1B2E4A" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/license-MIT-0E7C66" alt="MIT license"/>
  <img src="https://img.shields.io/badge/GUI-Qt%20(PySide6)-1B2E4A" alt="PySide6"/>
  <img src="https://img.shields.io/badge/platform-macOS%20%7C%20Windows%20%7C%20Linux-0E7C66" alt="Cross platform"/>
</p>

---

## 🧭 What it does

When one market sneezes, how hard do the others catch a cold — and **who is infecting whom**?

SpilloverLab answers that question quantitatively. You feed it a panel of daily returns (equities, commodities, FX, crypto — anything), and it estimates a vector autoregression, computes the **generalized forecast-error variance decomposition** (Koop–Pesaran–Potter / Pesaran–Shin), and reports the full set of **Diebold–Yilmaz (2012, 2014) connectedness measures**:

- 📊 **Connectedness table** — how much of each market's forecast-error variance is due to shocks from every other market, with directional `TO`, `FROM` and `NET` margins
- 🕸️ **Spillover network** — a directed graph of the strongest net pairwise flows: green nodes are net *transmitters* of shocks, red nodes are net *receivers*
- 📈 **Rolling dynamics** — the total connectedness index through time, so crisis episodes (when systems "tighten up") jump out of the chart
- 🔢 **One headline number** — the total connectedness index, i.e. the share of forecast-error variance in the system that comes from *cross*-market shocks

This is the workhorse methodology behind a large empirical literature on contagion and risk transmission — the same machinery used to study COVID-19 spillovers across global sectors, crypto–equity linkages, and oil–FX dependence.

## 🖼️ Screenshots

**The Diebold–Yilmaz connectedness table**, heat-shaded by pairwise spillover intensity. The bottom-right cell of the `TO` row is the total connectedness index:

![Connectedness table](docs/screenshots/connectedness_table.png)

**The spillover network.** Node size scales with gross transmission, arrows show the strongest net pairwise flows (transmitter → receiver), and node labels report net connectedness in percentage points:

![Spillover network](docs/screenshots/spillover_network.png)

**Rolling connectedness.** In the demo panel a simulated crisis regime pushes the total index from ~50% to over 80% — exactly the pattern documented around 2008 and March 2020 in the empirical literature:

![Rolling dynamics](docs/screenshots/rolling_dynamics.png)

## 🚀 Quick start

You need Python 3.10+ ([python.org/downloads](https://www.python.org/downloads/)). Then:

```bash
# 1. Get the code
git clone https://github.com/alessandrogaudio03-wq/spillover-lab.git
cd spillover-lab

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
.venv\Scripts\activate           # Windows (PowerShell)

# 3. Install
pip install -e .

# 4. Launch
spilloverlab
```

Then click **Load demo panel** → **Run analysis**. That's it — no API keys, no accounts.

> 💡 You can also launch without installing: `python run_app.py`

## 📂 Using your own data

SpilloverLab reads a plain CSV: **first column = dates, one column per asset**, either prices or returns.

```csv
date,US_EQ,EU_EQ,JP_EQ,GOLD,OIL,BTC
2019-01-02,0.0069,1.3679,0.9010,1.4220,-2.3394,-0.6816
2019-01-03,-1.3587,-2.5870,0.3362,-0.2830,0.5719,6.9128
```

A helper script builds a real global panel from Yahoo Finance in one command:

```bash
pip install yfinance
python scripts/fetch_data.py                       # default 6-asset global panel
python scripts/fetch_data.py --tickers ^GSPC ^FTSE GC=F BTC-USD --start 2015-01-01
```

Load the resulting CSV via **Open CSV…**, pick a transform (log returns from prices, |r| or r² as volatility proxies), set the VAR order `p`, forecast horizon `H` and rolling window, and hit **Run analysis**.

> ⚠️ **Note on the bundled dataset**: `data/sample_returns.csv` is *simulated* (a factor model with an engineered crisis regime, see `scripts/make_sample_data.py`). It exists so the app works out of the box offline. For any real analysis, build your own panel with `scripts/fetch_data.py`.

## 🧮 Methodology in 60 seconds

1. **VAR(p)** — the panel $y_t \in \mathbb{R}^N$ is modeled as $y_t = c + \sum_{k=1}^{p} A_k\, y_{t-k} + \varepsilon_t$, estimated by OLS (`src/spilloverlab/core/var_model.py`).
2. **Generalized FEVD** — the H-step forecast-error variance of each variable is decomposed into shares attributable to shocks in every variable, using the order-invariant generalized decomposition of Koop, Pesaran & Potter (1996) and Pesaran & Shin (1998). Rows are normalized to sum to one (`core/connectedness.py`).
3. **Connectedness measures** — following Diebold & Yilmaz (2012, 2014): pairwise directional $C_{i \leftarrow j}$, total directional `TO`/`FROM`, `NET = TO − FROM`, net pairwise flows (the network's edges), and the total connectedness index $\mathcal{C} = \frac{1}{N}\sum_{i \neq j} \tilde{\theta}_{ij} \times 100$.
4. **Rolling windows** — the whole pipeline re-estimated on a moving window to trace connectedness through time.

Everything is implemented in plain NumPy/pandas — no econometrics black boxes — so each step can be checked line-by-line against the papers.

## 🧪 Tests

The estimator is validated against known ground truths (a simulated VAR with known coefficients and known spillover direction, independence limits, adding-up constraints):

```bash
pip install pytest
pytest
```

Continuous integration runs the suite on every push (see `.github/workflows/ci.yml`).

## 📦 Building a standalone app (macOS `.app` / Windows `.exe`)

> 🍎 **Mac App Store**: a complete submission kit lives in `packaging/macos/`
> (PyInstaller spec, sandbox entitlements, one-command sign & package script).
> Follow the step-by-step guide in
> [`docs/APP_STORE_SUBMISSION.md`](docs/APP_STORE_SUBMISSION.md).

For direct distribution (e.g. GitHub Releases):

```bash
pip install pyinstaller

# macOS
pyinstaller --noconfirm --windowed --name SpilloverLab \
    --icon assets/icon.icns --add-data "src/spilloverlab/app/assets:spilloverlab/app/assets" \
    --paths src run_app.py

# Windows
pyinstaller --noconfirm --windowed --name SpilloverLab ^
    --icon assets/icon.ico --add-data "src/spilloverlab/app/assets;spilloverlab/app/assets" ^
    --paths src run_app.py
```

The bundle appears in `dist/` — `SpilloverLab.app` on macOS, `SpilloverLab/SpilloverLab.exe` on Windows — and can be attached to a GitHub Release.

## 🗂️ Project structure

```
spillover-lab/
├── src/spilloverlab/
│   ├── core/               # the econometrics (no GUI dependencies)
│   │   ├── var_model.py    #   VAR(p) by OLS, MA representation, stability
│   │   ├── connectedness.py#   GFEVD + all Diebold–Yilmaz measures
│   │   └── datatools.py    #   CSV loading, transforms, summary stats
│   ├── app/                # the Qt desktop app
│   │   ├── main_window.py  #   sidebar, tabs, background estimation worker
│   │   ├── plots.py        #   network + rolling canvases (matplotlib)
│   │   └── theme.py        #   design tokens & stylesheet
│   └── __main__.py         # entry point
├── scripts/                # data fetching, demo simulation, screenshots
├── tests/                  # pytest suite for the estimators
├── data/                   # bundled (simulated) demo panel
└── assets/                 # logo & platform icons
```

The `core` package is GUI-free, so you can also use it as a library:

```python
import pandas as pd
from spilloverlab.core.connectedness import connectedness

panel = pd.read_csv("data/sample_returns.csv", index_col=0, parse_dates=True)
res = connectedness(panel, lags=2, horizon=10)
print(res.table().round(1))
print(f"Total connectedness: {res.total:.1f}%")
```

## 🗺️ Roadmap

- [ ] TVP-VAR connectedness (Antonakakis–Gabauer) as an alternative to rolling windows
- [ ] Frequency-domain decomposition (Baruník–Křehlík) — short- vs long-run spillovers
- [ ] Export: connectedness tables to Excel/LaTeX, charts to PNG/SVG
- [ ] Elastic-net VAR for large panels (N > 20)

## 📚 References

- Diebold, F.X. & Yilmaz, K. (2012). *Better to give than to receive: Predictive directional measurement of volatility spillovers.* International Journal of Forecasting, 28(1), 57–66.
- Diebold, F.X. & Yilmaz, K. (2014). *On the network topology of variance decompositions.* Journal of Econometrics, 182(1), 119–134.
- Koop, G., Pesaran, M.H. & Potter, S.M. (1996). *Impulse response analysis in nonlinear multivariate models.* Journal of Econometrics, 74(1), 119–147.
- Pesaran, M.H. & Shin, Y. (1998). *Generalized impulse response analysis in linear multivariate models.* Economics Letters, 58(1), 17–29.

## 📄 License

MIT — see [LICENSE](LICENSE).
