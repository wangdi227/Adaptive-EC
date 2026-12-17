"""Fig. 12 rebuilt with staggered markers on the coincident threshold curves.

Adaptive-EC, BFT-Store and Dynamic-EC share the same data (the commit rule
3f < n), so a single line carries all three series and they are told apart by
their markers, placed at different x positions along that line.  The legend is
unchanged in labels, colours, markers and order.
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
OUT = HERE / "figures_bft"
OUT.mkdir(exist_ok=True)

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["DejaVu Serif"],
        "font.size": 8,
        "axes.labelsize": 8,
        "legend.fontsize": 6.6,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "axes.linewidth": 0.6,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.major.size": 2.6,
        "ytick.major.size": 2.6,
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
    "Filecoin (reported 20% assumption)": "#6A3D9A",
}
M = {
    "Tree-shaped Adaptive-EC": "s",
    "BFT-Store": "^",
    "Dynamic-EC (middle risk)": "D",
    "Sia (10/30)": "o",
    "Storj (29/80)": "v",
    "Filecoin (reported 20% assumption)": "P",
}
L = {
    "Tree-shaped Adaptive-EC": "Adaptive-EC",
    "BFT-Store": "BFT-Store",
    "Dynamic-EC (middle risk)": "Dynamic-EC",
    "Sia (10/30)": "Sia",
    "Storj (29/80)": "Storj",
    "Filecoin (reported 20% assumption)": "Filecoin",
}
SHARED = ("Tree-shaped Adaptive-EC", "BFT-Store", "Dynamic-EC (middle risk)")
LEGEND_ORDER = (
    "Tree-shaped Adaptive-EC",
    "BFT-Store",
    "Dynamic-EC (middle risk)",
    "Filecoin (reported 20% assumption)",
    "Sia (10/30)",
    "Storj (29/80)",
)


def load(method: str) -> tuple[list[float], list[float]]:
    df = pd.read_csv(RESULTS / "byzantine_systems_summary.csv")
    df = df[(df.metric == "success_rate") & (df.method == method)]
    df = df.sort_values("corrupt_fraction")
    return (
        (df.corrupt_fraction.to_numpy(float) * 100).tolist(),
        (df["mean"].to_numpy(float) * 100).tolist(),
    )


def main() -> None:
    fig, ax = plt.subplots(figsize=(3.35, 2.55))

    shared_x, shared_y = load(SHARED[0])
    ax.plot(shared_x, shared_y, color=C[SHARED[0]], lw=1.25, zorder=6)

    # Stagger the markers of the three coincident series along the same line.
    for offset, method in enumerate(SHARED):
        ax.plot(
            shared_x,
            shared_y,
            ls="none",
            marker=M[method],
            ms=3.6,
            mfc=C[method],
            mec="white",
            mew=0.7,
            markevery=(offset, len(SHARED)),
            zorder=7,
        )

    for method in ("Filecoin (reported 20% assumption)", "Sia (10/30)", "Storj (29/80)"):
        x, y = load(method)
        ax.plot(
            x,
            y,
            color=C[method],
            marker=M[method],
            ms=3.2,
            mec="white",
            mew=0.6,
            linewidth=1.05,
            markevery=2,
            zorder=3,
        )

    ax.axvline(100 / 3, color="#888888", lw=0.6, ls=(0, (4, 2)), zorder=1)
    ax.text(100 / 3 + 0.8, 52, r"$n/3$", fontsize=7, color="#555555")

    ax.set_xlim(0, 50)
    ax.set_ylim(-3, 104)
    ax.set_xticks([0, 10, 20, 30, 40, 50])
    ax.set_xlabel(r"Byzantine nodes among $n$ (%)")
    ax.set_ylabel("Successful retrievals (%)")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#DDDDDD", linewidth=0.45)
    ax.set_axisbelow(True)
    ax.tick_params(direction="out", pad=1.5)

    handles = [
        Line2D([0], [0], color=C[m], lw=1.1, marker=M[m], ms=3.4,
               mec="white", mew=0.6, label=L[m])
        for m in LEGEND_ORDER
    ]
    ax.legend(handles=handles, loc="lower left", handlelength=1.5,
              borderaxespad=0.25, labelspacing=0.28, handletextpad=0.5)

    fig.savefig(OUT / "Fig5_markers.pdf")
    fig.savefig(OUT / "Fig5_markers.png", dpi=400)
    plt.close(fig)
    print("written", OUT)


if __name__ == "__main__":
    main()
