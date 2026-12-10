"""Regenerate the experiment figures for the revised manuscript (unified K rule)."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from model import MIB, K_PIPELINE_W, adaptive_k, k_opt_real, k_security_bound

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
OUT = HERE / "figures"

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
}
M = {
    "Tree-shaped Adaptive-EC": "s",
    "BFT-Store": "^",
    "Dynamic-EC (middle risk)": "D",
    "Sia (10/30)": "o",
    "Storj (29/80)": "v",
    "Filecoin (3 replicas, no PoRep)": "P",
}
L = {
    "Tree-shaped Adaptive-EC": "Adaptive-EC",
    "BFT-Store": "BFT-Store",
    "Dynamic-EC (middle risk)": "Dynamic-EC",
    "Sia (10/30)": "Sia",
    "Storj (29/80)": "Storj",
    "Filecoin (3 replicas, no PoRep)": "Filecoin",
}
ORDER = [
    "Tree-shaped Adaptive-EC",
    "BFT-Store",
    "Dynamic-EC (middle risk)",
    "Sia (10/30)",
    "Storj (29/80)",
    "Filecoin (3 replicas, no PoRep)",
]


def _clean(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#DDDDDD", linewidth=0.45)
    ax.set_axisbelow(True)


def _panel(ax, tag):
    ax.set_title(tag, loc="left", fontsize=8, color="#555555", pad=2.0)

ADAPTIVE = "Tree-shaped Adaptive-EC"


def _line(ax, x, y, m, yscale=1.0):
    """Draw one series; Adaptive-EC coincides with BFT-Store, so it is drawn as a
    translucent band with open markers on top of the other curves."""
    y = y / yscale
    if m == ADAPTIVE:
        ax.plot(x, y, color=C[m], lw=4.2, alpha=0.40, solid_capstyle="round",
                zorder=5, label=L[m])
        ax.plot(x, y, ls="none", marker="s", ms=3.2, mfc="white", mec=C[m],
                mew=1.0, zorder=7)
    else:
        ax.plot(x, y, color=C[m], marker=M[m], ms=2.6, lw=1.1,
                ls="-" if m != "BFT-Store" else (0, (4, 1.5)), zorder=3, label=L[m])


def fig_bft() -> None:
    sys_df = pd.read_csv(RESULTS / "byzantine_systems_summary.csv")
    sys_df = sys_df[sys_df.metric == "success_rate"]
    fig, ax = plt.subplots(figsize=(3.35, 2.55))
    for method in [
        "Tree-shaped Adaptive-EC",
        "BFT-Store",
        "Dynamic-EC (middle risk)",
        "Filecoin (reported 20% assumption)",
        "Sia (10/30)",
        "Storj (29/80)",
    ]:
        group = sys_df[sys_df.method == method].sort_values("corrupt_fraction")
        if group.empty:
            continue
        x = group.corrupt_fraction.to_numpy(float) * 100
        y = group["mean"].to_numpy(float) * 100
        key = method if method in C else "Filecoin (3 replicas, no PoRep)"
        shift = 1.2 if method == "BFT-Store" else 0.0
        ax.plot(
            np.clip(x + shift, 0, 50),
            y,
            color=C[key],
            marker=M[key],
            markersize=2.6,
            linewidth=1.6 if method == "Tree-shaped Adaptive-EC" else 1.0,
            linestyle="-" if method != "BFT-Store" else (0, (4, 1.5)),
            markevery=2,
            label=L.get(method, "Filecoin"),
            zorder=3 if method == "Tree-shaped Adaptive-EC" else 2,
        )
    ax.axvline(100 / 3, color="#888888", lw=0.6, ls=(0, (4, 2)), zorder=1)
    ax.text(100 / 3 + 0.8, 52, r"$n/3$", fontsize=7, color="#555555")
    ax.set_xlim(0, 50)
    ax.set_ylim(-3, 104)
    ax.set_xticks([0, 10, 20, 30, 40, 50])
    ax.set_xlabel(r"Byzantine nodes among $n$ (%)")
    ax.set_ylabel("Successful retrievals (%)")
    _clean(ax)
    ax.legend(loc="lower left", handlelength=1.6, borderaxespad=0.2)
    fig.savefig(OUT / "Fig5.pdf")
    fig.savefig(OUT / "Fig5.png", dpi=400)
    plt.close(fig)


def fig_k_selection() -> None:
    fig, axes = plt.subplots(2, 1, figsize=(3.35, 4.6))

    # (a) unconstrained optimum versus the security bound at n = 100
    ax = axes[0]
    sizes = np.logspace(np.log10(0.05), np.log10(200), 160)
    kap = np.array([k_opt_real(100, s * MIB) for s in sizes])
    kk = np.array([adaptive_k(100, int(s * MIB)) for s in sizes])
    ax.plot(sizes, kap, color="#0072B2", lw=1.1, ls=(0, (3, 2)), label=r"$\kappa(S)$ (unconstrained)")
    ax.plot(sizes, kk, color="#009E73", lw=1.6, label=r"$k=\min(\kappa,k_{\rm sec})$")
    ax.axhline(k_security_bound(100), color="#D55E00", lw=0.9, ls="-.", label=r"$k_{\rm sec}(100)$")
    ax.axvline(0.22, color="#888888", lw=0.6, ls=":")
    ax.text(0.24, 6, r"$S^{*}\!\approx\!0.22$ MiB", fontsize=6.5, color="#555555")
    ax.set_xscale("log")
    ax.set_xlim(0.05, 200)
    ax.set_ylim(0, 70)
    ax.set_ylabel("Data shards $k$")
    _clean(ax)
    ax.legend(loc="lower right", handlelength=1.8)

    # (b) sensitivity to the weight ratio at n = 100
    ax = axes[1]
    ratios = [(0.5, "0.50"), (0.1, "0.10"), (0.05, "0.05"), (0.02, "0.02")]
    colors = ["#009E73", "#56B4E9", "#0072B2", "#6A3D9A"]
    sec = k_security_bound(100)
    grid = np.logspace(np.log10(0.01), np.log10(20), 200)
    for (r, lab), col in zip(ratios, colors):
        vals = []
        for s in grid:
            a = r * 100 * s
            d = 1.5 * s * MIB / (1e9 / 8)
            num = K_PIPELINE_W * (a - d)
            kappa = np.sqrt(max(num, 0) / (1.5 * 0.1)) if num > 0 else np.inf
            vals.append(min(sec, max(1, round(kappa if np.isfinite(kappa) else sec))))
        ax.plot(grid, vals, color=col, lw=1.3, label=r"$C_A/C_B=$" + lab)
    ax.axhline(sec, color="#D55E00", lw=0.9, ls="-.")
    ax.set_xscale("log")
    ax.set_xlim(0.01, 20)
    ax.set_ylim(0, 46)
    ax.set_ylabel("Data shards $k$")
    _clean(ax)
    ax.legend(loc="upper left", handlelength=1.8, ncol=1, columnspacing=0.8,
              frameon=True, facecolor="white", framealpha=0.92, edgecolor="none")
    fig.supxlabel(r"Object size $S$ (MiB), $n=100$", fontsize=8)
    fig.tight_layout(h_pad=1.0, rect=(0, 0.03, 1, 1))
    fig.tight_layout(h_pad=1.0)
    fig.savefig(OUT / "Fig6.pdf")
    fig.savefig(OUT / "Fig6.png", dpi=400)
    plt.close(fig)


def fig_storage() -> None:
    df = pd.read_csv(RESULTS / "scaling_summary.csv")
    df = df[df.metric == "storage_amplification"]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.62))
    ax = axes[0]
    sub = df[df.sweep == "block_size"]
    for m in ORDER:
        g = sub[sub.method == m].sort_values("block_size_mib")
        if g.empty:
            continue
        _line(ax, g.block_size_mib, g["mean"], m)
    ax.set_xlabel(r"Block size (MiB), $n=100$")
    ax.set_ylabel("Storage amplification")
    _clean(ax)
    ax = axes[1]
    sub = df[df.sweep == "node_count"]
    for m in ORDER:
        g = sub[sub.method == m].sort_values("node_count")
        if g.empty:
            continue
        _line(ax, g.node_count, g["mean"], m)
    ax.set_xlabel(r"Node count $n$, 50 MiB block")
    ax.set_ylabel("Storage amplification")
    _clean(ax)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=6, frameon=False,
               fontsize=6.2, handlelength=1.5, columnspacing=1.2,
               bbox_to_anchor=(0.5, 1.0), borderaxespad=0.0)
    _panel(axes[0], "(a)")
    _panel(axes[1], "(b)")
    fig.tight_layout(rect=(0, 0, 1, 0.9), w_pad=1.6)
    fig.savefig(OUT / "Fig7.pdf")
    fig.savefig(OUT / "Fig7.png", dpi=400)
    plt.close(fig)


def fig_latency(metric: str, stem: str, ylabel: str) -> None:
    df = pd.read_csv(RESULTS / "scaling_summary.csv")
    df = df[df.metric == metric]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.62))
    ax = axes[0]
    sub = df[df.sweep == "block_size"]
    for m in ORDER:
        g = sub[sub.method == m].sort_values("block_size_mib")
        if g.empty:
            continue
        _line(ax, g.block_size_mib, g["mean"], m, yscale=1000.0)
    ax.set_xlabel(r"Block size (MiB), $n=100$")
    ax.set_ylabel(ylabel)
    _clean(ax)
    ax = axes[1]
    sub = df[df.sweep == "node_count"]
    for m in ORDER:
        g = sub[sub.method == m].sort_values("node_count")
        if g.empty:
            continue
        _line(ax, g.node_count, g["mean"], m, yscale=1000.0)
    ax.set_xlabel(r"Node count $n$, 50 MiB block")
    ax.set_ylabel(ylabel)
    _clean(ax)
    axes[0].legend(loc="upper left", handlelength=1.5, ncol=2, columnspacing=0.8)
    _panel(axes[0], "(a)")
    _panel(axes[1], "(b)")
    fig.tight_layout(w_pad=1.6)
    fig.savefig(OUT / stem)
    fig.savefig(OUT / (stem.replace(".pdf", ".png")), dpi=400)
    plt.close(fig)


def fig_repair(mode: str, stem: str) -> None:
    df = pd.read_csv(RESULTS / "endpoint_kdynamic_summary.csv")
    lat = df[(df.metric == "latency_ms") & (df.failure_mode == mode)]
    net = df[(df.metric == "network_bytes") & (df.failure_mode == mode)]
    methods = [
        "Adaptive-EC tree repair",
        "BFT-Store-style full re-encode",
        "Dynamic-EC (middle risk)",
    ]
    names = ["Adaptive-EC", "BFT-Store", "Dynamic-EC"]
    colors = ["#009E73", "#D55E00", "#0072B2"]
    sizes = [1, 4, 8]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.5))
    w = 0.26
    x = np.arange(len(sizes))
    for i, (m, nm, col) in enumerate(zip(methods, names, colors)):
        vals, err = [], []
        nets = []
        for s in sizes:
            row = lat[(lat.method == m) & (lat.block_size_mib == s)].iloc[0]
            vals.append(row["mean"] / 1000)
            err.append((row["ci95_high"] - row["ci95_low"]) / 2000)
            nets.append(net[(net.method == m) & (net.block_size_mib == s)].iloc[0]["mean"] / MIB)
        axes[0].bar(x + (i - 1) * w, vals, w, color=col, label=nm, yerr=err,
                    error_kw=dict(lw=0.6, capsize=1.5))
        axes[1].bar(x + (i - 1) * w, nets, w, color=col, label=nm)
    for ax in axes:
        ax.set_xticks(x)
        ax.set_xticklabels([f"{s} MiB" for s in sizes])
        _clean(ax)
    axes[0].set_ylabel("Repair latency (s)")
    axes[1].set_ylabel("Network overhead (MiB)")
    axes[0].legend(loc="upper left", handlelength=1.2)
    _panel(axes[0], "(a)")
    _panel(axes[1], "(b)")
    fig.tight_layout(w_pad=1.6)
    fig.savefig(OUT / stem)
    fig.savefig(OUT / (stem.replace(".pdf", ".png")), dpi=400)
    plt.close(fig)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig_bft()
    fig_k_selection()
    fig_storage()
    fig_latency("write_latency_ms", "Fig8a.pdf", "Write latency (s)")
    fig_latency("read_latency_ms", "Fig8b.pdf", "Read latency (s)")
    fig_repair("graceful", "Fig9.pdf")
    fig_repair("abrupt", "Fig10.pdf")
    print("figures written to", OUT.resolve())


if __name__ == "__main__":
    main()
