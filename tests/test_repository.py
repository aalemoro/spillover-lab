"""What the repository says about itself: the bundled panel, the README."""

import contextlib
import importlib.util
import io
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_bundled_panel_is_the_one_the_script_simulates(tmp_path):
    simulated = load_script("make_sample_data").simulate()
    path = tmp_path / "sample_returns.csv"
    simulated.to_csv(path, index_label="date", lineterminator="\n")
    bundled = (ROOT / "data" / "sample_returns.csv").read_bytes().replace(b"\r\n", b"\n")
    assert path.read_bytes() == bundled


def test_the_app_carries_the_same_panel():
    packaged = ROOT / "src" / "spilloverlab" / "app" / "assets" / "sample_returns.csv"
    assert packaged.read_bytes() == (ROOT / "data" / "sample_returns.csv").read_bytes()


def blocks(language):
    return re.findall(rf"```{language}\n(.*?)```", README, flags=re.S)


def test_the_library_example_prints_what_the_readme_shows(monkeypatch):
    code = next(b for b in blocks("python") if "connectedness(panel" in b)
    shown = next(b for b in blocks("text") if b.startswith("       US_EQ"))
    monkeypatch.chdir(ROOT)
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        exec(compile(code, "README.md", "exec"), {})
    assert printed.getvalue() == shown


def test_the_csv_example_is_the_start_of_the_bundled_panel():
    shown = next(b for b in blocks("csv"))
    bundled = (ROOT / "data" / "sample_returns.csv").read_text().splitlines()
    assert shown.splitlines() == bundled[:3]


def test_the_figures_the_readme_gives_for_the_demo_panel():
    """Whole panel 73.4%. With the default window the rolling index sits
    around 47% before the simulated crisis and passes 80% inside it."""
    from spilloverlab.core.connectedness import connectedness, rolling_connectedness

    panel = pd.read_csv(ROOT / "data" / "sample_returns.csv", index_col=0, parse_dates=True)
    assert f"{connectedness(panel, lags=2, horizon=10).total:.1f}%" == "73.4%"
    total = rolling_connectedness(panel, window=200, lags=2, horizon=10, step=5)["total"]
    # Loadings start to rise at observation 640 (scripts/make_sample_data.py).
    calm = total[total.index < panel.index[640]]
    assert round(calm.mean()) == 47 and calm.max() < 52
    assert 81 < total.max() < 82
    assert "from about 47% to over 80%" in README


def test_the_pictures_the_readme_shows_exist():
    for path in re.findall(r"\]\((docs/[^)]+\.png)\)", README) + re.findall(r'src="([^"]+\.png)"', README):
        assert (ROOT / path).is_file(), path
