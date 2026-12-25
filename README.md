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

**Rolling connectedness.** In the demo panel a simulated crisis regime pushes the total index from about 47% to over 80%, the kind of jump that studies of 2008 and of March 2020 report. The panel is simulated: the picture shows what the chart does, not a finding:

![Rolling dynamics](docs/screenshots/rolling_dynamics.png)

## 🚀 Quick start

You need Python 3.10+ ([python.org/downloads](https://www.python.org/downloads/)). Then:

```bash
# 1. Get the code
git clone https://github.com/aalemoro/spillover-lab.git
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
2019-01-02,-0.0997,1.2765,0.8157,1.4007,-2.4095,-0.7638
2019-01-03,-0.9794,-2.2619,0.6396,-0.2072,0.8212,7.2054
```

Those are the first rows of the bundled demo panel. Gaps of up to three rows take the last value and rows that are still incomplete are dropped; a column with no numbers in it is left out. A series cannot be named `FROM`, `TO` or `NET`, the margins of the table: rename such a column (`NET` is a ticker).

A helper script builds a real global panel from Yahoo Finance in one command:

```bash
pip install yfinance
python scripts/fetch_data.py                       # default 6-asset global panel
python scripts/fetch_data.py --tickers ^GSPC ^FTSE GC=F BTC-USD --start 2015-01-01
```

The script writes daily log returns in percent to `data/returns.csv`. Two things it does to the prices, and says when it does them:

- Bitcoin trades every day and exchanges do not, so days on which at most half of the series have a price are left out. Kept in, every weekend would add two rows where Bitcoin moves and everything else returns exactly zero.
- There is no log return into or out of a price that is zero or negative. With the default tickers that is the front WTI future on 20 April 2020 (−37.63): that day and the next are left out.

A market closed on a day when most others trade keeps its last price, for up to three days, and so returns zero that day.

On 25 December 2026 the first command left out 1,250 days and wrote 2,756 observations of the six series, from 5 January 2016 on; the second left out 1,361 and wrote 3,015 of four ([CI run](https://github.com/aalemoro/spillover-lab/actions/runs/51737393363), which also loads each file and prints its table).

Load the resulting CSV via **Open CSV…**, pick a transform (log returns from prices, |r| or r² as volatility proxies), set the VAR order `p`, forecast horizon `H` and rolling window, and hit **Run analysis**. Log returns need positive prices: a zero or negative one is refused with the name of the series and the day, instead of being dropped (the front WTI future settled below zero on 20 April 2020).

> ⚠️ **Note on the bundled dataset**: `data/sample_returns.csv` is *simulated* (a factor model with an engineered crisis regime, see `scripts/make_sample_data.py`). It exists so the app works out of the box offline. For any real analysis, build your own panel with `scripts/fetch_data.py`.

## 🧮 Methodology in 60 seconds

1. **VAR(p)** — the panel $y_t \in \mathbb{R}^N$ is modeled as $y_t = c + \sum_{k=1}^{p} A_k\, y_{t-k} + \varepsilon_t$, estimated by OLS (`src/spilloverlab/core/var_model.py`).
2. **Generalized FEVD** — the H-step forecast-error variance of each variable is decomposed into shares attributable to shocks in every variable, using the order-invariant generalized decomposition of Koop, Pesaran & Potter (1996) and Pesaran & Shin (1998). Rows are normalized to sum to one (`core/connectedness.py`).
3. **Connectedness measures** — following Diebold & Yilmaz (2012, 2014): pairwise directional $C_{i \leftarrow j}$, total directional `TO`/`FROM`, `NET = TO − FROM`, net pairwise flows (the network's edges), and the total connectedness index $\mathcal{C} = \frac{1}{N}\sum_{i \neq j} \tilde{\theta}_{ij} \times 100$.
4. **Rolling windows** — the whole pipeline re-estimated on a moving window to trace connectedness through time.

Everything is implemented in plain NumPy/pandas — no econometrics black boxes — so each step can be checked line-by-line against the papers.

## 🧪 Tests

```bash
pip install pytest
pytest
```

The estimator is checked against answers that are known beforehand:

- a simulated VAR(2) with an intercept, whose two lag matrices come back in their places, and least-squares residuals that are orthogonal to every regressor;
- the generalized decomposition in closed form: with no dynamics the share of one series in another is their squared correlation; with uncorrelated shocks it equals the Cholesky decomposition, computed in the test from the moving-average matrices; reordering the series reorders the table and changes nothing else;
- the table and its margins on a decomposition written by hand, and each rolling row against the same window estimated alone;
- the bundled panel, regenerated by `scripts/make_sample_data.py` and compared byte for byte, and the output shown in this README;
- the app itself, driven on Qt's offscreen platform: **Load demo panel** and **Run analysis** through the real buttons and the background worker, the table on screen against the library's, and the messages for files it cannot use.

Continuous integration (`.github/workflows/ci.yml`) runs the core tests on Python 3.10, 3.11 and 3.12 with NumPy and pandas alone, once more with the oldest NumPy and pandas the project allows, and the whole suite with the app after the install of the Quick start on Linux and Windows, where it also starts the app three ways (`spilloverlab`, `python run_app.py`, `python -m spilloverlab`). A second job builds the standalone app with the PyInstaller commands below on Windows and starts what they produce. On macOS both jobs run when the workflow is started by hand, because GitHub's macOS runners are often not free within the fifteen minutes a job may wait: they last passed on 25 December 2026, on macOS 26 and Apple silicon: [the suite and the three ways of starting the app](https://github.com/aalemoro/spillover-lab/actions/runs/51737393363/job/159940117749), and [the standalone app and the App Store spec](https://github.com/aalemoro/spillover-lab/actions/runs/51737029909/job/159938968297). The links go to the jobs: other macOS jobs of the same runs were cancelled or still waiting for a runner.

## 📦 Building a standalone app (macOS `.app` / Windows `.exe`)

> 🍎 **Mac App Store**: a submission kit lives in `packaging/macos/`
> (PyInstaller spec, sandbox entitlements, one-command sign & package script).
> Follow the step-by-step guide in
> [`docs/APP_STORE_SUBMISSION.md`](docs/APP_STORE_SUBMISSION.md).
> CI builds the bundle from the spec and starts it; signing, the installer
> package and the upload need your own certificates and are not run there.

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

Run from the repository root, it prints the table of the demo panel:

```text
       US_EQ  EU_EQ  JP_EQ  GOLD   OIL   BTC  FROM
US_EQ   23.5   20.3   19.2  13.0  13.5  10.6  76.5
EU_EQ   20.2   23.3   19.1  13.6  13.4  10.4  76.7
JP_EQ   19.3   19.5   23.6  13.4  13.7  10.5  76.4
GOLD    15.8   16.7   16.2  28.6  12.9   9.8  71.4
OIL     16.3   16.5   16.4  13.1  28.1   9.5  71.9
BTC     14.9   15.0   14.9  11.5  11.0  32.7  67.3
TO      86.6   88.1   85.7  64.6  64.4  50.9  73.4
NET     10.1   11.3    9.3  -6.8  -7.5 -16.4   NaN
Total connectedness: 73.4%
```

Read a row as "where the variance of this series comes from" and a column as "where the shocks of this series go". `FROM` is a row's total from the others, `TO` a column's total to the others, `NET` is `TO − FROM`, and the cell where `TO` meets `FROM` is the total index.

## ⚠️ Limitations

- **No inference.** The table and the indices are point estimates: there are no standard errors or bootstrap bands, so a difference between two windows may be noise.
- **You choose `p`, `H` and the window.** The app offers no information criterion, and the indices move with all three. A VAR(p) with a constant has `1 + N·p` coefficients per equation: with a short window and many series it is estimated on very few observations per coefficient.
- **Stationarity is not checked.** A file of prices left on "None (data are already returns)" is estimated as it is. `VARResult.is_stable()` exists in the library; the app does not call it.
- **Gaps are filled with the last value**, for up to three rows. That is right for prices and repeats a return in a panel of returns: fill or drop gaps yourself in that case.
- **The volatility proxies are |r| and r² of daily returns.** Range-based and realized measures need high/low or intraday data, which the app does not read.
- **Rows are normalized to sum to 100**, as in Diebold and Yilmaz (2012), so a `TO` total can exceed 100 and the generalized shares are not the orthogonal ones.
- **Rolling windows only.** No time-varying-parameter VAR and no frequency decomposition yet (see the roadmap). A panel shorter than a window still gets its table and network; the rolling tab says that no window fits.
- **The bundled panel is simulated.** Its numbers illustrate the charts and say nothing about markets.
- **The window has been seen by CI offscreen.** The tests drive the real widgets without a display on Linux and Windows at every push, and on macOS when the workflow is started by hand; the screenshots were rendered the same way by `scripts/make_screenshots.py`. `scripts/fetch_data.py` needs Yahoo Finance: CI runs its two commands only when the workflow is started by hand, last on 25 December 2026.

For research and teaching. Not investment advice.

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

Built with AI assistance.
