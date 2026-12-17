"""Rebuild Figs. 5, 6, 10 and 12 with one shared line per coincident cluster.

In the revised manuscript Adaptive-EC and BFT-Store carry exactly the same
numbers (both run with k = n - 2f), and in the storage figure Sia and Filecoin
coincide at the three-replica point.  Drawing them as separate curves hid the
second series of each pair under the first: BFT-Store disappeared below the
Adaptive-EC band in the two latency figures, and Sia disappeared below Filecoin
in the storage figure.  Here every cluster is drawn once, and the members of a
cluster are told apart by their own markers, placed at different x positions
along the shared line.  The legend keeps its labels, colours, markers and order.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
OUT = HERE / "figures_matched"
OUT.mkdir(exist_ok=True)

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["DejaVu Serif"],
        "font.size": 8,
        "axes.labelsize": 8,
        "axes.titlesize": 8,
        "legend.fontsize": 6.5,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "axes.linewidth": 0.6,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "legend.frameon": False,
        "pdf.fonttype": 42,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02,
    }
)

C = {
    "Tree-shaped Adaptive-EC": "#009E73",
    "BFT-Store": "#D55E00",
    "Dynamic-EC (middle risk)": "#0072B2",
    "Sia (10/30)": "#E69F00",
    "Storj (29/80)": "#CC79A7",
    "Filecoin (3 replicas, no PoRep)": "#6A3D9A",
    "Filecoin (reported 20% assumption)": "#6A3D9A",
}
M = {
    "Tree-shaped Adaptive-EC": "s",
    "BFT-Store": "^",
    "Dynamic-EC (middle risk)": "D",
    "Sia (10/30)": "o",
    "Storj (29/80)": "v",
    "Filecoin (3 replicas, no PoRep)": "P",
    "Filecoin (reported 20% assumption)": "P",
}
L = {
    "Tree-shaped Adaptive-EC": "Adaptive-EC",
    "BFT-Store": "BFT-Store",
    "Dynamic-EC (middle risk)": "Dynamic-EC",
    "Sia (10/30)": "Sia",
    "Storj (29/80)": "Storj",
    "Filecoin (3 replicas, no PoRep)": "Filecoin",
    "Filecoin (reported 20% assumption)": "Filecoin",
}
ORDER = [
    "Tree-shaped Adaptive-EC",
    "BFT-Store",
    "Dynamic-EC (middle risk)",
    "Sia (10/30)",
    "Storj (29/80)",
    "Filecoin (3 replicas, no PoRep)",
]
ADAPTIVE = "Tree-shaped Adaptive-EC"
BFT = "BFT-Store"
SIA = "Sia (10/30)"
FILECOIN = "Filecoin (3 replicas, no PoRep)"

PHASE = {ADAPTIVE: 0, BFT: 1, "Dynamic-EC (middle risk)": 2, SIA: 0, "Storj (29/80)": 1, FILECOIN: 2}


def _clean(ax) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#DDDDDD", linewidth=0.45)
    ax.set_axisbelow(True)


def _legend(ax, legend_order, **kw) -> None:
    handles = [
        Line2D([0], [0], color=C[m], lw=1.1, marker=M[m], ms=3.0,
               mec="white", mew=0.5, label=L[m])
        for m in legend_order
    ]
    ax.legend(handles=handles, **kw)


def _assign_phases(curves, n_phase):
    """Give every series a marker phase so that no two series whose curves run
    close together share a phase.  Returns None when n_phase phases are not
    enough."""
    ymin = min(y.min() for _, y in curves.values())
    ymax = max(y.max() for _, y in curves.values())
    tol = 0.03 * max(ymax - ymin, 1e-12)
    level = {m: float(y.mean()) for m, (_, y) in curves.items()}

    phase = {}
    for m in curves:
        placed = False
        for p in range(n_phase):
            if all(abs(level[m] - level[m2]) > tol for m2, p2 in phase.items() if p2 == p):
                phase[m] = p
                placed = True
                break
        if not placed:
            return None
    return phase


def _panel(ax, df, metric, sweep, xcol, ylabel, clusters, yscale=1.0):
    """One panel: a shared line per cluster, staggered markers per series."""
    curves = {}
    for m in ORDER:
        g = df[(df.metric == metric) & (df.sweep == sweep) & (df.method == m)].sort_values(xcol)
        if g.empty:
            continue
        curves[m] = (g[xcol].to_numpy(float), g["mean"].to_numpy(float) / yscale)

    partners = {m for cl in clusters for m in cl[1:]}
    for m, (x, y) in curves.items():
        if m in partners:
            continue
        ax.plot(x, y, color=C[m], lw=1.15, solid_capstyle="round", zorder=4)

    phase = _assign_phases(curves, 3) or _assign_phases(curves, 6)
    for m, (x, y) in curves.items():
        ax.plot(x, y, ls="none", marker=M[m], ms=3.0, mfc=C[m], mec="white",
                mew=0.6, markevery=(phase[m], 6 if max(phase.values()) > 2 else 3),
                zorder=6)

    ax.set_ylabel(ylabel)
    _clean(ax)


def fig_latency(metric: str, stem: str, ylabel: str) -> None:
    df = pd.read_csv(RESULTS / "scaling_summary.csv")
    clusters = [[ADAPTIVE, BFT]]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.62))

    _panel(axes[0], df, metric, "block_size", "block_size_mib", ylabel, clusters, 1000.0)
    axes[0].set_xlabel(r"Block size (MiB), $n=100$")

    _panel(axes[1], df, metric, "node_count", "node_count", ylabel, clusters, 1000.0)
    axes[1].set_xlabel(r"Node count $n$, 50 MiB block")

    _legend(axes[0], ORDER, loc="upper left", handlelength=1.5, ncol=2,
            columnspacing=0.8, borderaxespad=0.3, labelspacing=0.25,
            bbox_to_anchor=(0.0, 0.92))
    for ax, lab in zip(axes, ("(a)", "(b)")):
        ax.set_title(lab, loc="left", fontsize=7.0, pad=2)
    fig.tight_layout(w_pad=1.6)
    fig.savefig(OUT / stem)
    fig.savefig(OUT / stem.replace(".pdf", ".png"), dpi=400)
    plt.close(fig)


def fig_storage() -> None:
    df = pd.read_csv(RESULTS / "scaling_summary.csv")
    clusters = [[ADAPTIVE, BFT], [SIA, FILECOIN]]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.62))

    _panel(axes[0], df, "storage_amplification", "block_size", "block_size_mib",
           "Storage amplification", clusters)
    axes[0].set_xlabel(r"Block size (MiB), $n=100$")

    _panel(axes[1], df, "storage_amplification", "node_count", "node_count",
           "Storage amplification", clusters)
    axes[1].set_xlabel(r"Node count $n$, 50 MiB block")

    handles = [
        Line2D([0], [0], color=C[m], lw=1.1, marker=M[m], ms=3.0,
               mec="white", mew=0.5, label=L[m])
        for m in ORDER
    ]
    fig.legend(handles=handles, loc="upper center", ncol=6, frameon=False,
               fontsize=6.2, handlelength=1.5, columnspacing=1.2,
               bbox_to_anchor=(0.5, 1.0), borderaxespad=0.0)
    fig.tight_layout(rect=(0, 0, 1, 0.9), w_pad=1.6)
    fig.savefig(OUT / "Fig7.pdf")
    fig.savefig(OUT / "Fig7.png", dpi=400)
    plt.close(fig)


def fig_bft() -> None:
    df = pd.read_csv(RESULTS / "byzantine_systems_summary.csv")
    df = df[df.metric == "success_rate"]
    shared = (ADAPTIVE, BFT, "Dynamic-EC (middle risk)")
    legend_order = (ADAPTIVE, BFT, "Dynamic-EC (middle risk)",
                    "Filecoin (reported 20% assumption)", SIA, "Storj (29/80)")

    def load(m):
        g = df[df.method == m].sort_values("corrupt_fraction")
        return (g.corrupt_fraction.to_numpy(float) * 100,
                g["mean"].to_numpy(float) * 100)

    fig, ax = plt.subplots(figsize=(3.35, 2.55))
    sx, sy = load(shared[0])
    ax.plot(sx, sy, color=C[shared[0]], lw=1.25, zorder=6)
    for offset, m in enumerate(shared):
        ax.plot(sx, sy, ls="none", marker=M[m], ms=3.6, mfc=C[m], mec="white",
                mew=0.7, markevery=(offset, len(shared)), zorder=7)

    for m in ("Filecoin (reported 20% assumption)", SIA, "Storj (29/80)"):
        x, y = load(m)
        ax.plot(x, y, color=C[m], marker=M[m], ms=3.2, mec="white", mew=0.6,
                linewidth=1.05, markevery=2, zorder=3)

    ax.axvline(100 / 3, color="#888888", lw=0.6, ls=(0, (4, 2)), zorder=1)
    ax.text(100 / 3 + 0.8, 52, r"$n/3$", fontsize=7, color="#555555")
    ax.set_xlim(0, 50)
    ax.set_ylim(-3, 104)
    ax.set_xticks([0, 10, 20, 30, 40, 50])
    ax.set_xlabel(r"Byzantine nodes among $n$ (%)")
    ax.set_ylabel("Successful retrievals (%)")
    _clean(ax)
    ax.tick_params(direction="out", pad=1.5)
    _legend(ax, legend_order, loc="lower left", handlelength=1.5,
            borderaxespad=0.25, labelspacing=0.28, handletextpad=0.5)
    fig.savefig(OUT / "Fig5.pdf")
    fig.savefig(OUT / "Fig5.png", dpi=400)
    plt.close(fig)


def main() -> None:
    fig_latency("write_latency_ms", "Fig8(a).pdf", "Write latency (s)")
    fig_latency("read_latency_ms", "Fig8(b).pdf", "Read latency (s)")
    fig_storage()
    fig_bft()
    print("written", OUT.resolve())


if __name__ == "__main__":
    main()

