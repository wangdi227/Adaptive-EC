# -*- coding: utf-8 -*-
"""Revised Fig. 5 (write latency) and Fig. 6 (read latency).

Changes relative to make_figures.py:
  1. Adaptive-EC is drawn as a thin solid line with white square markers over a
     light 95% CI band, instead of a 4.2 pt translucent ribbon, so the other
     series stay visible underneath.
  2. BFT-Store is drawn as an amber dashed line with a white halo and zorder 6,
     so it stays visible where it coincides with Adaptive-EC.  The two series
     are identical in the data, which the legend now says.
  3. Legend handles are proxy artists that match what is actually plotted.
  4. Fig. 6(b) shows the change relative to the n = 10 value of the same scheme,
     because all six schemes lie within 0.3% of each other on the absolute axis.
"""
from __future__ import annotations

import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
OUT = HERE / "figures_revised"
OUT.mkdir(exist_ok=True)

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["DejaVu Serif"],
        "font.size": 8,
        "axes.labelsize": 8,
        "legend.fontsize": 6.5,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "axes.linewidth": 0.6,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "legend.frameon": False,
        "legend.handlelength": 1.5,
        "legend.handletextpad": 0.4,
        "legend.labelspacing": 0.3,
        "legend.borderaxespad": 0.2,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02,
    }
)

ADAPTIVE = "Tree-shaped Adaptive-EC"
BFT = "BFT-Store"

C = {
    ADAPTIVE: "#009E73",
    BFT: "#D55E00",
    "Dynamic-EC (middle risk)": "#0072B2",
    "Sia (10/30)": "#E69F00",
    "Storj (29/80)": "#CC79A7",
    "Filecoin (3 replicas, no PoRep)": "#6A3D9A",
}
M = {
    ADAPTIVE: "s",
    BFT: "^",
    "Dynamic-EC (middle risk)": "D",
    "Sia (10/30)": "o",
    "Storj (29/80)": "v",
    "Filecoin (3 replicas, no PoRep)": "P",
}
L = {
    ADAPTIVE: "Adaptive-EC",
    BFT: "BFT-Store",
    "Dynamic-EC (middle risk)": "Dynamic-EC",
    "Sia (10/30)": "Sia",
    "Storj (29/80)": "Storj",
    "Filecoin (3 replicas, no PoRep)": "Filecoin",
}
ORDER = [
    ADAPTIVE,
    BFT,
    "Dynamic-EC (middle risk)",
    "Sia (10/30)",
    "Storj (29/80)",
    "Filecoin (3 replicas, no PoRep)",
]

HALO = [pe.Stroke(linewidth=2.4, foreground="white"), pe.Normal()]


def clean(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#DDDDDD", linewidth=0.45)
    ax.set_axisbelow(True)


def series(ax, g, m, yscale=1000.0, xcol="block_size_mib"):
    """One series in seconds.  Adaptive-EC keeps its CI as a light band."""
    x = g[xcol].to_numpy(float)
    y = g["mean"].to_numpy(float) / yscale
    if m == ADAPTIVE:
        lo = g["ci95_low"].to_numpy(float) / yscale
        hi = g["ci95_high"].to_numpy(float) / yscale
        ax.fill_between(x, lo, hi, color=C[m], alpha=0.18, lw=0, zorder=2)
        ax.plot(x, y, color=C[m], lw=1.0, zorder=4)
        ax.plot(x, y, ls="none", marker=M[m], ms=3.2, mfc="white",
                mec=C[m], mew=1.0, zorder=5)
    elif m == BFT:
        ax.plot(x, y, color=C[m], marker=M[m], ms=2.6, lw=1.1,
                ls=(0, (4, 1.5)), zorder=6, path_effects=HALO)
    else:
        ax.plot(x, y, color=C[m], marker=M[m], ms=2.6, lw=1.1, zorder=3)


def legend_handles():
    h = []
    for m in ORDER:
        if m == ADAPTIVE:
            h.append(Line2D([], [], color=C[m], lw=2.6, marker="s", ms=3.2,
                            mfc="white", mec=C[m], mew=1.0, label=L[m]))
        elif m == BFT:
            h.append(Line2D([], [], color=C[m], lw=1.1, marker="^", ms=2.6,
                            ls=(0, (4, 1.5)), path_effects=HALO,
                            label="BFT-Store (coincides)"))
        else:
            h.append(Line2D([], [], color=C[m], lw=1.1, marker=M[m], ms=2.6,
                            label=L[m]))
    return h


def fig_latency(metric, stem, ylabel, relative_b=False):
    df = pd.read_csv(RESULTS / "scaling_summary.csv")
    df = df[df.metric == metric]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.62))

    ax = axes[0]
    sub = df[df.sweep == "block_size"]
    for m in ORDER:
        g = sub[sub.method == m].sort_values("block_size_mib")
        if not g.empty:
            series(ax, g, m)
    ax.set_xlabel(r"Block size (MiB), $n=100$")
    ax.set_ylabel(ylabel)
    clean(ax)

    ax = axes[1]
    sub = df[df.sweep == "node_count"]
    if relative_b:
        for m in ORDER:
            g = sub[sub.method == m].sort_values("node_count")
            if g.empty:
                continue
            base = g["mean"].to_numpy(float)[0]
            pct = (g["mean"].to_numpy(float) / base - 1.0) * 100.0
            if m == ADAPTIVE:
                ax.plot(g.node_count, pct, color=C[m], lw=1.0, zorder=4)
                ax.plot(g.node_count, pct, ls="none", marker="s", ms=3.2,
                        mfc="white", mec=C[m], mew=1.0, zorder=5)
            elif m == BFT:
                ax.plot(g.node_count, pct, color=C[m], marker="^", ms=2.6,
                        lw=1.1, ls=(0, (4, 1.5)), zorder=6, path_effects=HALO)
            else:
                ax.plot(g.node_count, pct, color=C[m], marker=M[m], ms=2.6,
                        lw=1.1, zorder=3)
        ax.axhline(0, color="#999999", lw=0.6, zorder=1)
        ax.set_xlabel(r"Node count $n$, 50 MiB block")
        ax.set_ylabel(r"Read latency change vs $n=10$ (%)")
    else:
        for m in ORDER:
            g = sub[sub.method == m].sort_values("node_count")
            if not g.empty:
                series(ax, g, m, xcol="node_count")
        ax.set_xlabel(r"Node count $n$, 50 MiB block")
        ax.set_ylabel(ylabel)
    clean(ax)

    axes[0].legend(handles=legend_handles(), loc="upper left", ncol=2,
                   columnspacing=0.8)
    fig.tight_layout(w_pad=1.6)
    fig.savefig(OUT / stem)
    fig.savefig(OUT / stem.replace(".pdf", ".png"), dpi=400)
    plt.close(fig)
    print("wrote", OUT / stem)


if __name__ == "__main__":
    fig_latency("write_latency_ms", "Fig8a_revised.pdf", "Write latency (s)")
    fig_latency("read_latency_ms", "Fig8b_revised.pdf", "Read latency (s)",
                relative_b=True)
