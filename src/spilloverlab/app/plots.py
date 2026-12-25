"""Matplotlib canvases embedded in the Qt app.

Two views:
- NetworkCanvas   : the Diebold-Yilmaz (2014) spillover network. Nodes sit on
                    a circle; size scales with gross transmission TO others,
                    color marks net transmitters vs net receivers, and curved
                    arrows show the strongest net pairwise flows.
- RollingCanvas   : total connectedness through time (top) and per-asset net
                    directional connectedness (bottom).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch

from ..core.connectedness import ConnectednessResult
from . import theme


def _base_figure() -> Figure:
    fig = Figure(facecolor=theme.PANEL, constrained_layout=True)
    return fig


class NetworkCanvas(FigureCanvasQTAgg):
    def __init__(self) -> None:
        super().__init__(_base_figure())
        self._placeholder()

    def _placeholder(self) -> None:
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.axis("off")
        ax.text(
            0.5, 0.5, "Run an analysis to draw the spillover network",
            ha="center", va="center", color=theme.MUTED, fontsize=11,
        )
        self.draw_idle()

    def show_result(self, res: ConnectednessResult, top_edges: int = 10) -> None:
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.set_facecolor(theme.PANEL)
        ax.axis("off")
        ax.set_xlim(-1.45, 1.45)
        ax.set_ylim(-1.30, 1.30)
        ax.set_aspect("equal")

        n = res.n
        angles = np.pi / 2 - 2 * np.pi * np.arange(n) / n
        xs, ys = np.cos(angles), np.sin(angles)

        # --- edges: strongest net pairwise flows, transmitter -> receiver ---
        npw = res.net_pairwise
        pairs = [(i, j, npw[i, j]) for i in range(n) for j in range(n)
                 if i != j and npw[i, j] > 0]
        pairs.sort(key=lambda t: t[2], reverse=True)
        pairs = pairs[:top_edges]
        max_flow = max((p[2] for p in pairs), default=1.0)

        for i, j, flow in pairs:
            w = 0.6 + 3.4 * flow / max_flow
            alpha = 0.25 + 0.55 * flow / max_flow
            arrow = FancyArrowPatch(
                (xs[i], ys[i]), (xs[j], ys[j]),
                connectionstyle="arc3,rad=0.14",
                arrowstyle="-|>", mutation_scale=10 + 6 * flow / max_flow,
                lw=w, color=theme.INK, alpha=alpha,
                shrinkA=16, shrinkB=16, zorder=1,
            )
            ax.add_patch(arrow)

        # --- nodes ---
        to_others = res.to_others
        sizes = 380 + 1400 * (to_others / max(to_others.max(), 1e-9))
        colors = [theme.SIGNAL if v >= 0 else theme.ALERT for v in res.net]
        ax.scatter(xs, ys, s=sizes, c=colors, edgecolors="white",
                   linewidths=2.0, zorder=3)

        for k, name in enumerate(res.names):
            r_lab = 1.20
            ax.text(r_lab * xs[k], r_lab * ys[k], name,
                    ha="center", va="center", fontsize=10, fontweight="bold",
                    color=theme.INK, zorder=4)
            ax.text(xs[k], ys[k], f"{res.net[k]:+.0f}",
                    ha="center", va="center", fontsize=8.5,
                    color="white", fontweight="bold", zorder=4)

        ax.set_title(
            f"Net spillover network   \u00b7   node label = NET (pp)   \u00b7   "
            f"top {len(pairs)} net pairwise flows",
            fontsize=10, color=theme.MUTED, pad=8,
        )
        self.draw_idle()


class RollingCanvas(FigureCanvasQTAgg):
    def __init__(self) -> None:
        super().__init__(_base_figure())
        self.show_message("Run an analysis to plot rolling connectedness")

    def show_message(self, text: str) -> None:
        """A line of text in place of the chart: before the first analysis,
        and when the last one had no rolling window to show."""
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.axis("off")
        ax.text(
            0.5, 0.5, text,
            ha="center", va="center", color=theme.MUTED, fontsize=11,
        )
        self.draw_idle()

    def show_result(self, roll: pd.DataFrame, window: int) -> None:
        self.figure.clear()
        ax1, ax2 = self.figure.subplots(2, 1, sharex=True,
                                        height_ratios=[1.25, 1.0])

        for ax in (ax1, ax2):
            ax.set_facecolor(theme.PANEL)
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
            for side in ("left", "bottom"):
                ax.spines[side].set_color(theme.LINE)
            ax.tick_params(colors=theme.MUTED, labelsize=8.5)
            ax.grid(axis="y", color=theme.LINE, lw=0.7, alpha=0.8)

        ax1.plot(roll.index, roll["total"], color=theme.SIGNAL, lw=1.8)
        ax1.fill_between(roll.index, roll["total"], color=theme.SIGNAL, alpha=0.12)
        ax1.set_ylabel("Total connectedness (%)", fontsize=9, color=theme.INK)
        ax1.set_title(f"Rolling window of {window} observations", fontsize=10,
                      color=theme.MUTED, loc="left")

        net_cols = [c for c in roll.columns if c.startswith("net_")]
        cmap = ["#16233B", "#0E7C66", "#C4453C", "#B8860B", "#5B6DBF", "#7A4E8C",
                "#2E7D9A", "#8C5E3C"]
        for k, col in enumerate(net_cols):
            ax2.plot(roll.index, roll[col], lw=1.3,
                     color=cmap[k % len(cmap)], label=col[4:])
        ax2.axhline(0, color=theme.MUTED, lw=0.8, ls="--", alpha=0.7)
        ax2.set_ylabel("Net directional (pp)", fontsize=9, color=theme.INK)
        ax2.legend(ncols=min(len(net_cols), 6), fontsize=8, frameon=False,
                   loc="upper left")

        self.draw_idle()
