"""Generate the revised Figs. 5, 6, 10 and 11.

Removes Sia and Storj, adds Han et al. regenerating codes (MSR and MBR) and
Pyramid Codes (BPC constructed from the same (n,k) MDS code with two local
groups, one local parity block per group, and the remaining global parities).
Only the four modified figures are written into the manuscript working copy.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
WORK = HERE / "figures"
CODE = HERE
RESULTS = CODE / "results"
WORK.mkdir(exist_ok=True)
sys.path.insert(0, str(CODE))

from model import K_PIPELINE_W, MIB, bft_store_k  # noqa: E402
from run_scaling_experiments import _link_medians, load_calibration  # noqa: E402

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
    "Pyramid": "#CC79A7",
    "Regen. MSR": "#B2182B",
    "Regen. MBR": "#4D4D4D",
    "Filecoin (3 replicas, no PoRep)": "#6A3D9A",
}
M = {
    "Tree-shaped Adaptive-EC": "s",
    "BFT-Store": "^",
    "Dynamic-EC (middle risk)": "D",
    "Pyramid": "o",
    "Regen. MSR": "*",
    "Regen. MBR": "X",
    "Filecoin (3 replicas, no PoRep)": "P",
}
L = {
    "Tree-shaped Adaptive-EC": "Adaptive-EC",
    "BFT-Store": "BFT-Store",
    "Dynamic-EC (middle risk)": "Dynamic-EC",
    "Pyramid": "Pyramid",
    "Regen. MSR": "Regen. MSR",
    "Regen. MBR": "Regen. MBR",
    "Filecoin (3 replicas, no PoRep)": "Filecoin",
}
LS = {
    "Tree-shaped Adaptive-EC": "-",
    "BFT-Store": (0, (4, 1.5)),
    "Dynamic-EC (middle risk)": "-",
    "Pyramid": (0, (4, 1.5, 1, 1.5)),
    "Regen. MSR": (0, (2, 1.2)),
    "Regen. MBR": (0, (4, 1.5, 1, 1.5)),
    "Filecoin (3 replicas, no PoRep)": (0, (5, 2)),
}
ORDER = [
    "Tree-shaped Adaptive-EC",
    "BFT-Store",
    "Dynamic-EC (middle risk)",
    "Pyramid",
    "Regen. MSR",
    "Regen. MBR",
    "Filecoin (3 replicas, no PoRep)",
]
ADAPTIVE = "Tree-shaped Adaptive-EC"


def clean(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#DDDDDD", linewidth=0.45)
    ax.set_axisbelow(True)


def rc_geometry(n: int) -> tuple[int, int]:
    k = bft_store_k(n)
    return k, 2 * k - 2


def rc_alpha_beta(block_bytes: float, n: int, kind: str):
    k, d = rc_geometry(n)
    if kind == "MSR":
        alpha = block_bytes / k
        beta = block_bytes / (k * (d - k + 1))
    else:
        symbols = k * d - k * (k - 1) / 2
        beta = block_bytes / symbols
        alpha = d * beta
    return alpha, k, d, beta


def add_new_scaling(summary: pd.DataFrame, calibration) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    points = summary[["sweep", "block_size_mib", "node_count"]].drop_duplicates()
    for point in points.itertuples(index=False):
        n = int(point.node_count)
        block_bytes = float(point.block_size_mib) * MIB
        for method in ("Regen. MSR", "Regen. MBR", "Pyramid"):
            vals = {"write_latency_ms": [], "read_latency_ms": [],
                    "storage_amplification": []}
            for seed in range(30):
                upload, download, rtt = _link_medians(n, seed)
                if method == "Pyramid":
                    k = bft_store_k(n)
                    shard = math.ceil(block_bytes / k)
                    stored = (n + 1) * shard
                    encode_s = block_bytes / calibration.encode_bytes_s
                    integrity_s = stored / calibration.fingerprint_bytes_s
                    write_s = encode_s + integrity_s + shard / upload + rtt
                    rounds = max(1, math.ceil((k - 1) / K_PIPELINE_W))
                    read_s = (
                        block_bytes / calibration.fingerprint_bytes_s
                        + block_bytes / calibration.decode_bytes_s
                        + shard / download
                        + rounds * rtt
                    )
                else:
                    kind = method.replace("Regen. ", "")
                    alpha, k, _, _ = rc_alpha_beta(block_bytes, n, kind)
                    stored = n * alpha + 28 * n
                    encode_s = block_bytes / calibration.encode_bytes_s
                    integrity_s = stored / calibration.fingerprint_bytes_s
                    write_s = encode_s + integrity_s + alpha / upload + rtt
                    downloaded = k * alpha
                    read_s = (
                        downloaded / calibration.fingerprint_bytes_s
                        + downloaded / calibration.decode_bytes_s
                        + alpha / download
                        + max(1, math.ceil((k - 1) / K_PIPELINE_W)) * rtt
                    )
                vals["write_latency_ms"].append(write_s * 1000)
                vals["read_latency_ms"].append(read_s * 1000)
                vals["storage_amplification"].append(stored / block_bytes)
            for metric, series in vals.items():
                rows.append(
                    {
                        "sweep": point.sweep,
                        "method": method,
                        "block_size_mib": point.block_size_mib,
                        "node_count": point.node_count,
                        "metric": metric,
                        "mean": float(np.mean(series)),
                        "ci95_low": np.nan,
                        "ci95_high": np.nan,
                    }
                )
    return pd.concat([summary, pd.DataFrame(rows)], ignore_index=True)


HEIGHT_COLORS = ["#66C2A5", "#2CA25F", "#009E73", "#006D4E", "#004C38"]
HEIGHT_MARKERS = ["o", "s", "^", "D", "v"]
MAX_HEIGHT = 4


def _tree_k(block_mib: float, n: int) -> int:
    """Parameter rule of the manuscript for one tree node."""
    k_max = bft_store_k(n)
    best_k, best_cost = 1, math.inf
    for k in range(1, k_max + 1):
        storage = 0.5 * n * block_mib / k
        network = 0.5 * 1.5 * (k - 1) / 8.0 * (
            0.1 + block_mib * 8.0 / (1000.0 * k)
        )
        if storage + network < best_cost:
            best_cost, best_k = storage + network, k
    return best_k


def _read_by_height(block_mib: float, n: int, seed: int, calibration) -> list[float]:
    block_bytes = block_mib * MIB
    k0 = _tree_k(block_mib, n)
    _, download, rtt = _link_medians(n, seed)
    shard0 = math.ceil(block_bytes / k0)
    current = (
        block_bytes / calibration.fingerprint_bytes_s
        + block_bytes / calibration.decode_bytes_s
        + shard0 / download
        + max(1, math.ceil(k0 / 32)) * rtt
    )
    values = [current]
    parent_shard = shard0
    for level in range(1, MAX_HEIGHT + 1):
        n_l = max(1, n - level)
        k_l = _tree_k(parent_shard / MIB, n_l)
        shard_l = math.ceil(parent_shard / k_l)
        current += (
            parent_shard / calibration.fingerprint_bytes_s
            + parent_shard / calibration.decode_bytes_s
            + shard_l / download
            + max(1, math.ceil(k_l / 32)) * rtt
        )
        values.append(current)
        parent_shard = shard_l
    return values


def add_read_heights(summary: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    calibration = load_calibration(RESULTS)
    points = summary[["sweep", "block_size_mib", "node_count"]].drop_duplicates()
    for point in points.itertuples(index=False):
        block = float(point.block_size_mib)
        n = int(point.node_count)
        values = np.array(
            [_read_by_height(block, n, seed, calibration) for seed in range(30)],
            float,
        ).mean(axis=0)
        for height, value in enumerate(values):
            rows.append(
                {
                    "sweep": point.sweep,
                    "height": height,
                    "block_size_mib": point.block_size_mib,
                    "node_count": point.node_count,
                    "read_latency_s": float(value),
                }
            )
    return pd.DataFrame(rows)


def draw_read_latency(df: pd.DataFrame) -> None:
    heights = add_read_heights(df)
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.08))
    panels = [
        ("block_size", "block_size_mib", r"Block size (MiB), $n=100$"),
        ("node_count", "node_count", r"Node count $n$, 50 MiB block"),
    ]
    for ax, (sweep, xcol, xlabel) in zip(axes, panels):
        sub = df[(df.metric == "read_latency_ms") & (df.sweep == sweep)]

        # Adaptive-EC at tree heights 0--4.
        hsub = heights[heights.sweep == sweep]
        for h in range(MAX_HEIGHT + 1):
            g = hsub[hsub.height == h].sort_values(xcol)
            ax.plot(
                g[xcol], g["read_latency_s"],
                color=HEIGHT_COLORS[h], lw=1.45 if h == 0 else 1.15,
                zorder=6,
            )
            ax.plot(
                g[xcol], g["read_latency_s"],
                ls="none", marker=HEIGHT_MARKERS[h], ms=2.7,
                mfc=HEIGHT_COLORS[h], mec="white", mew=0.4,
                markevery=(h % 2, 2), zorder=8,
            )

        # Other schemes, retaining the styling of the revised Fig. 5.
        for m in ORDER:
            if m == ADAPTIVE:
                continue
            g = sub[sub.method == m].sort_values(xcol)
            if g.empty:
                continue
            x = g[xcol].to_numpy(float)
            y = g["mean"].to_numpy(float) / 1000.0
            if m == "BFT-Store":
                ax.plot(x, y, color=C[m], lw=1.05, ls=LS[m], zorder=9)
                ax.plot(x, y, ls="none", marker=M[m], ms=3.0, mfc=C[m],
                        mec="white", mew=0.6, markevery=(1, 3), zorder=11)
            elif m in ("Regen. MSR", "Pyramid"):
                ax.plot(x, y, color=C[m], lw=1.15, ls=LS[m], zorder=10)
                ax.plot(x, y, ls="none", marker=M[m], ms=3.3, mfc=C[m],
                        mec="white", mew=0.4, markevery=(0, 6), zorder=12)
            elif m == "Regen. MBR":
                ax.plot(x, y, color=C[m], lw=1.2, ls=LS[m], zorder=7)
                ax.plot(x, y, ls="none", marker=M[m], ms=3.0, mfc=C[m],
                        mec="white", mew=0.4, markevery=(0, 6), zorder=8)
            else:
                ax.plot(x, y, color=C[m], lw=1.1, ls=LS[m], zorder=3)
                ax.plot(x, y, ls="none", marker=M[m], ms=2.8, mfc=C[m],
                        mec="white", mew=0.6, markevery=(0, 6), zorder=5)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Read latency (s)")
        clean(ax)

    handles = [
        Line2D([0], [0], color=HEIGHT_COLORS[h], lw=1.3,
               marker=HEIGHT_MARKERS[h], ms=2.7, mfc=HEIGHT_COLORS[h],
               mec="white", mew=0.35, label=f"Adaptive-EC, height {h}")
        for h in range(MAX_HEIGHT + 1)
    ]
    handles.extend(
        Line2D([0], [0], color=C[m], lw=1.1, marker=M[m], ms=3.0,
               mec="white", mew=0.5, ls=LS[m], label=L[m])
        for m in ORDER if m != ADAPTIVE
    )
    fig.legend(handles=handles, loc="lower center", ncol=4,
               handlelength=1.55, columnspacing=0.95,
               labelspacing=0.28, borderaxespad=0.0,
               bbox_to_anchor=(0.5, 0.0))
    for ax, lab in zip(axes, ("(a)", "(b)")):
        ax.set_title(lab, loc="left", fontsize=7.0, pad=2)
    fig.tight_layout(rect=(0.0, 0.20, 1.0, 1.0), w_pad=1.5)
    fig.savefig(WORK / "Fig8(b).pdf")
    fig.savefig(WORK / "Fig8(b).png", dpi=400)
    plt.close(fig)


def legend_handles() -> list[Line2D]:
    return [
        Line2D([0], [0], color=C[m], lw=1.15, marker=M[m], ms=3.0,
               mec="white", mew=0.5, ls=LS[m], label=L[m])
        for m in ORDER
    ]


def draw_latency(df: pd.DataFrame, metric: str, filename: str, ylabel: str) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.62))
    panels = [
        ("block_size", "block_size_mib", r"Block size (MiB), $n=100$"),
        ("node_count", "node_count", r"Node count $n$, 50 MiB block"),
    ]
    for ax, (sweep, xcol, xlabel) in zip(axes, panels):
        sub = df[(df.metric == metric) & (df.sweep == sweep)]
        for m in ORDER:
            g = sub[sub.method == m].sort_values(xcol)
            if g.empty:
                continue
            x = g[xcol].to_numpy(float)
            y = g["mean"].to_numpy(float) / 1000.0
            if m == ADAPTIVE:
                ax.plot(x, y, color=C[m], lw=1.2, zorder=4)
                ax.plot(x, y, ls="none", marker=M[m], ms=3.0, mfc=C[m],
                        mec="white", mew=0.6, markevery=(0, 3), zorder=6)
            elif m == "BFT-Store":
                ax.plot(x, y, color=C[m], lw=1.05, ls=LS[m], zorder=5)
                ax.plot(x, y, ls="none", marker=M[m], ms=3.0, mfc=C[m],
                        mec="white", mew=0.6, markevery=(1, 3), zorder=7)
            elif m in ("Regen. MSR", "Pyramid"):
                ax.plot(x, y, color=C[m], lw=1.15, ls=LS[m], zorder=8)
                ax.plot(x, y, ls="none", marker=M[m], ms=3.3, mfc=C[m],
                        mec="white", mew=0.4, markevery=(0, 6), zorder=9)
            elif m == "Regen. MBR":
                ax.plot(x, y, color=C[m], lw=1.2, ls=LS[m], zorder=7)
                ax.plot(x, y, ls="none", marker=M[m], ms=3.0, mfc=C[m],
                        mec="white", mew=0.4, markevery=(0, 6), zorder=8)
            else:
                ax.plot(x, y, color=C[m], lw=1.1, ls=LS[m], zorder=3)
                ax.plot(x, y, ls="none", marker=M[m], ms=2.8, mfc=C[m],
                        mec="white", mew=0.6, markevery=(0, 6), zorder=5)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        clean(ax)
    axes[0].legend(handles=legend_handles(), loc="upper left", ncol=2,
                   columnspacing=0.75, handlelength=1.45, labelspacing=0.22,
                   borderaxespad=0.25, bbox_to_anchor=(0.0, 0.98))
    for ax, lab in zip(axes, ("(a)", "(b)")):
        ax.set_title(lab, loc="left", fontsize=7.0, pad=2)
    fig.tight_layout(w_pad=1.6)
    fig.savefig(WORK / filename)
    fig.savefig(WORK / filename.replace(".pdf", ".png"), dpi=400)
    plt.close(fig)


def draw_storage() -> None:
    blocks = np.array([1, 4, 8, 16, 32, 64, 100])
    nodes = np.arange(10, 101, 5)
    labels = [
        "Adaptive-EC", "BFT-Store", "Dynamic-EC", "Pyramid",
        "Regen. MSR", "Regen. MBR", "Filecoin",
    ]
    keys = [
        "Adaptive-EC", "BFT-Store", "Dynamic-EC", "Pyramid",
        "Regen. MSR", "Regen. MBR", "Filecoin",
    ]
    colors = {
        "Adaptive-EC": "#009E73", "BFT-Store": "#D55E00",
        "Dynamic-EC": "#0072B2", "Pyramid": "#CC79A7",
        "Regen. MSR": "#B2182B", "Regen. MBR": "#4D4D4D",
        "Filecoin": "#6A3D9A",
    }
    markers = {
        "Adaptive-EC": "s", "BFT-Store": "^", "Dynamic-EC": "D",
        "Pyramid": "o", "Regen. MSR": "*", "Regen. MBR": "X",
        "Filecoin": "+",
    }
    linestyles = {
        "Adaptive-EC": "-", "BFT-Store": "-", "Dynamic-EC": "-",
        "Pyramid": "-.", "Regen. MSR": "-.", "Regen. MBR": ":",
        "Filecoin": "--",
    }

    def total_mib(method: str, n: int, block: float) -> float:
        f = (n - 1) // 3
        k = n - 2 * f
        if method == "Adaptive-EC":
            meta = (24 * n + 16 * k + 62) / MIB
            return n / k * block + meta
        if method == "BFT-Store":
            return n / k * block
        if method == "Dynamic-EC":
            return n / (n - 5 * f / 3) * block
        if method == "Pyramid":
            return (n + 1) / k * block
        if method == "Regen. MSR":
            return n / k * block + 28 * n / MIB
        if method == "Regen. MBR":
            d = 2 * k - 2
            symbols = k * d - k * (k - 1) / 2
            return n * d / symbols * block + 28 * n / MIB
        return 3.0 * block

    fig, ax = plt.subplots(1, 2, figsize=(7.1, 2.85))
    for s in keys:
        y = [total_mib(s, 100, b) for b in blocks]
        y2 = [total_mib(s, n, 50) for n in nodes]
        lw = 1.0 if s not in ("Pyramid", "Regen. MSR", "Regen. MBR") else 1.15
        z = 7 if s in ("Pyramid", "Regen. MSR") else 5
        ax[0].plot(blocks, y, color=colors[s], marker=markers[s], ms=3.2, lw=lw,
                   ls=linestyles[s], zorder=z)
        ax[1].plot(nodes, y2, color=colors[s], marker=markers[s], ms=3.0, lw=lw,
                   ls=linestyles[s], markevery=4, zorder=z)
    ax[0].set_xlabel("block size (MiB)")
    ax[0].set_ylabel("bytes stored per block (MiB)")
    ax[1].set_xlabel("node count")
    ax[1].set_ylabel("bytes stored per block (MiB)")
    for a in ax:
        clean(a)
        a.tick_params(direction="out", length=2.2, width=0.6)
    ax[0].set_title("(a)", loc="left", fontsize=7.0, pad=2)
    ax[1].set_title("(b)", loc="left", fontsize=7.0, pad=2)
    handles = [
        Line2D([0], [0], color=colors[s], lw=1.1, marker=markers[s], ms=3.0,
               mec="white", mew=0.4, ls=linestyles[s], label=s)
        for s in keys
    ]
    fig.legend(handles=handles, loc="upper center", ncol=4,
               bbox_to_anchor=(0.5, 1.02), handlelength=1.3, columnspacing=1.0,
               handletextpad=0.4, fontsize=6.2)
    fig.tight_layout(rect=(0, 0, 1, 0.86), w_pad=1.6)
    fig.savefig(WORK / "Fig7.pdf")
    fig.savefig(WORK / "Fig7.png", dpi=400)
    plt.close(fig)


def draw_tolerance() -> None:
    def tol_adaptive(n: int) -> int:
        return 2 * (n - 1) / 3

    def tol_dynamic(n: int) -> int:
        return math.ceil(5 * ((n - 1) // 3) / 3)

    def tol_rc_msr(n: int) -> int:
        k, d = rc_geometry(n)
        return math.floor((n - d) / 2)

    def tol_rc_mbr(n: int) -> int:
        k, _ = rc_geometry(n)
        return math.floor((n - k) / 2)

    F = {
        "Adaptive-EC": tol_adaptive,
        "BFT-Store": tol_adaptive,
        "Dynamic-EC": tol_dynamic,
        "Filecoin": lambda n: n - 1,
        "Regen. MSR": tol_rc_msr,
        "Regen. MBR": tol_rc_mbr,
    }
    colors = {
        "Adaptive-EC": "#009E73", "BFT-Store": "#D55E00",
        "Dynamic-EC": "#0072B2", "Filecoin": "#6A3D9A",
        "Regen. MSR": "#B2182B", "Regen. MBR": "#4D4D4D",
    }
    markers = {
        "Adaptive-EC": "s", "BFT-Store": "^", "Dynamic-EC": "D",
        "Filecoin": "+", "Regen. MSR": "*", "Regen. MBR": "X",
    }
    linestyles = {
        "Adaptive-EC": "-", "BFT-Store": "-", "Dynamic-EC": "-",
        "Filecoin": "-", "Regen. MSR": "-.", "Regen. MBR": ":",
    }
    order = ["Adaptive-EC", "BFT-Store", "Dynamic-EC", "Filecoin",
             "Regen. MSR", "Regen. MBR"]
    ns = list(range(16, 101))
    ys = {m: [F[m](n) / n for n in ns] for m in order}
    fig, ax = plt.subplots(figsize=(3.5, 2.7))
    ax.plot(ns, ys["Adaptive-EC"], color=colors["Adaptive-EC"], lw=1.25, zorder=4)
    for m in ("Adaptive-EC", "BFT-Store"):
        ax.plot(ns, ys[m], ls="none", marker=markers[m], ms=3.2, mfc=colors[m],
                mec="white", mew=0.6,
                markevery=(0 if m == "Adaptive-EC" else 3, 6), zorder=6)
    for m in ("Dynamic-EC", "Filecoin"):
        ax.plot(ns, ys[m], color=colors[m], lw=1.05, zorder=3)
        ax.plot(ns, ys[m], ls="none", marker=markers[m], ms=3.0, mfc=colors[m],
                mec="white", mew=0.6, markevery=(0, 6), zorder=5)
    for m in ("Regen. MSR", "Regen. MBR"):
        ax.plot(ns, ys[m], color=colors[m], lw=1.2, ls=linestyles[m], zorder=7)
        ax.plot(ns, ys[m], ls="none", marker=markers[m],
                ms=3.5 if m == "Regen. MSR" else 3.0,
                mfc=colors[m], mec="white", mew=0.5,
                markevery=(0, 6), zorder=8)
    ax.set_xlabel("node count")
    ax.set_ylabel("tolerated fraction of nodes")
    ax.set_xlim(12, 104)
    ax.set_ylim(0, 1.04)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    clean(ax)
    ax.tick_params(direction="out", pad=1.5)
    handles = [
        Line2D([0], [0], color=colors[m], lw=1.1, marker=markers[m], ms=3.0,
               mec="white", mew=0.5, ls=linestyles[m], label=m)
        for m in order
    ]
    ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3,
              frameon=False, handlelength=1.5, columnspacing=0.9,
              handletextpad=0.4, borderaxespad=0.0, fontsize=6.0)
    fig.subplots_adjust(left=0.17, right=0.98, top=0.86, bottom=0.20)
    fig.savefig(WORK / "FigTolC.pdf")
    fig.savefig(WORK / "FigTolC.png", dpi=400)
    plt.close(fig)


def main() -> None:
    calibration = load_calibration(RESULTS)
    summary = pd.read_csv(RESULTS / "scaling_summary.csv")
    summary = summary[~summary.method.isin(["Sia (10/30)", "Storj (29/80)"])]
    summary = add_new_scaling(summary, calibration)
    draw_latency(summary, "write_latency_ms", "Fig8(a).pdf", "Write latency (s)")
    draw_read_latency(summary)
    draw_storage()
    draw_tolerance()
    print("figures written to", WORK)


if __name__ == "__main__":
    main()