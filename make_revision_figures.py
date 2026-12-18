"""Figures added for the second revision round."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RESULTS = Path(__file__).resolve().parent / "results"
OUT = Path(__file__).resolve().parent / "figures"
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
        "xtick.major.size": 2.4,
        "ytick.major.size": 2.4,
        "legend.frameon": False,
        "pdf.fonttype": 42,
    }
)

BLUE = "#0072B2"
GREEN = "#009E73"
ORANGE = "#D55E00"
GREY = "#555555"


def clean(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(direction="out", pad=1.5)


def fig_sensitivity() -> None:
    df = pd.read_csv(RESULTS / "sensitivity_summary.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.5))

    ax = axes[0]
    handles = []
    for node_count, style, marker in ((50, (0, (3, 2)), "o"), (100, "-", "s")):
        part = df[(df.axis == "w") & (df.node_count == node_count) & (np.isclose(df.block_mib, 100.0))]
        h, = ax.plot(part.axis_value, part.s_star_mib, color=BLUE, ls=style, marker=marker,
                     ms=3.2, lw=1.1, label=rf"$n={node_count}$")
        handles.append(h)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel("Pipeline width $w$")
    ax.set_ylabel(r"Crossover $S^{*}$ (MiB)")
    ax.set_xticks([1, 2, 4, 8])
    ax.set_xticklabels(["1", "2", "4", "8"])
    clean(ax)
    ax.legend(handles=handles, loc="lower left", fontsize=6.5, handlelength=1.8,
              borderaxespad=0.3, labelspacing=0.3)
    ax.text(0.5, 0.93, "(a)", transform=ax.transAxes, fontsize=8, color=GREY)

    ax = axes[1]
    handles = []
    for node_count, style, marker in ((50, (0, (3, 2)), "s"), (100, "-", "o")):
        part = df[(df.axis == "rtt_ms") & (df.node_count == node_count) & (np.isclose(df.block_mib, 100.0))]
        h, = ax.plot(part.axis_value, part.s_star_mib, color=ORANGE, ls=style, marker=marker,
                     ms=3.2, lw=1.1, label=rf"$n={node_count}$")
        handles.append(h)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Round-trip time (ms)")
    ax.set_ylabel(r"Crossover $S^{*}$ (MiB)")
    ax.set_xticks([10, 50, 100, 200])
    ax.set_xticklabels(["10", "50", "100", "200"])
    clean(ax)
    ax.legend(handles=handles, loc="upper left", fontsize=6.5, handlelength=1.8,
              borderaxespad=0.3, labelspacing=0.3)
    ax.text(0.72, 0.08, "(b)", transform=ax.transAxes, fontsize=8, color=GREY)
    from matplotlib.ticker import NullFormatter, NullLocator
    ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_minor_formatter(NullFormatter())

    fig.tight_layout(pad=0.3, w_pad=0.8)
    fig.savefig(OUT / "Fig11.pdf")
    fig.savefig(OUT / "Fig11.png", dpi=400)
    plt.close(fig)


def fig_tradeoff() -> None:
    df = pd.read_csv(RESULTS / "storage_tradeoff.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.5))
    chosen_k = float(df.loc[df.selected == 1, "k"].iloc[0])

    ax = axes[0]
    h1, = ax.plot(df.k, df.storage_amp, color=BLUE, lw=1.3, label="Storage amp.")
    ax.set_xlabel("Data shards $k$ ($n=50$)")
    ax.set_ylabel("Storage amplification")
    ax.set_xlim(2, 18.6)
    ax.set_ylim(0, 27)
    ax2 = ax.twinx()
    h2, = ax2.plot(df.k, df.repair_leave_mib, color=GREEN, lw=1.2, ls=(0, (3, 2)),
                   label="Repair traffic")
    ax2.set_ylabel("Repair traffic (MiB)")
    ax2.set_ylim(0, 1800)
    ax2.spines["top"].set_visible(False)
    ax2.tick_params(labelsize=7, pad=1.5)
    for axis in (ax, ax2):
        axis.axvline(chosen_k, color=GREY, lw=0.7, ls=":")
    ax.text(chosen_k - 0.5, 21.0, rf"$k^{{*}}={int(chosen_k)}$", fontsize=7.5, color=GREY, ha="right")
    clean(ax)
    ax.legend([h1, h2], [h1.get_label(), h2.get_label()], loc="upper center", ncol=2,
              fontsize=6.2, handlelength=1.5, columnspacing=1.4,
              bbox_to_anchor=(0.46, 1.0), borderaxespad=0.2)
    ax.text(0.87, 0.06, "(a)", transform=ax.transAxes, fontsize=8, color=GREY)

    ax = axes[1]
    ax.plot(df.k, df.cost_over_min, color=ORANGE, marker="o", ms=2.0, lw=1.1)
    ax.set_yscale("log")
    ax.set_xlabel("Data shards $k$")
    ax.set_ylabel(r"Cost $E(k)/E(k^{\ast})$")
    ax.set_xlim(2, 18.6)
    ax.axvline(chosen_k, color=GREY, lw=0.7, ls=":")
    clean(ax)
    ax.text(0.06, 0.9, "(b)", transform=ax.transAxes, fontsize=8, color=GREY)

    fig.tight_layout(pad=0.25, w_pad=2.2)
    fig.savefig(OUT / "Fig12.pdf")
    fig.savefig(OUT / "Fig12.png", dpi=400)
    plt.close(fig)


def fig_churn() -> None:
    raw = pd.read_csv(RESULTS / "churn_scaling_raw.csv")
    mask = (
        (raw["sweep"].to_numpy().astype(str) == "chain_length")
        & (raw["block_count"].to_numpy() == 64)
        & (raw["concurrency"].to_numpy() == 1)
        & (raw["mode"].to_numpy().astype(str) == "graceful")
    )
    depth = raw[mask].groupby("event")[["tree_depth", "tree_storage_mib", "full_storage_mib"]].mean()

    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.5))

    ax = axes[0]
    for concurrency, colour, marker in ((1, BLUE, "o"), (2, GREEN, "s"), (4, ORANGE, "^")):
        for mode, style, tag in (("graceful", "-", "graceful"),):
            sel = raw[
                (raw["sweep"].to_numpy().astype(str) == "chain_length")
                & (raw["block_count"].to_numpy() == 64)
                & (raw["concurrency"].to_numpy() == concurrency)
                & (raw["mode"].to_numpy().astype(str) == mode)
            ]
            curve = sel.groupby("event")["bytes_saved"].mean() * 100
            ax.plot(curve.index, curve.values, color=colour, ls=style, marker=marker,
                    ms=2.2, lw=1.0, label=rf"{concurrency} failure(s)")
    ax.set_xlabel("Membership event")
    ax.set_ylabel("Network overhead saved (%)")
    ax.set_xticks([1, 2, 4, 6, 8])
    ax.set_ylim(25, 90)
    clean(ax)
    ax.legend(loc="lower left", fontsize=5.4, handlelength=1.6)
    ax.text(0.03, 0.94, "(a)", transform=ax.transAxes, fontsize=8, color=GREY)

    ax = axes[1]
    ax.plot(depth.index, depth.tree_depth, color=BLUE, marker="o", ms=3.0, lw=1.1, label="Depth $D$")
    ax.set_xlabel("Membership event")
    ax.set_ylabel("Tree depth $D$")
    ax.set_xticks([1, 2, 4, 6, 8])
    ax.set_ylim(-0.2, 4.6)
    ax2 = ax.twinx()
    ax2.plot(depth.index, depth.tree_storage_mib, color=ORANGE, marker="s", ms=2.8, lw=1.0,
             ls=(0, (3, 2)), label="Tree storage")
    ax2.plot(depth.index, depth.full_storage_mib, color=GREY, lw=0.9, ls=":", label="Full re-encode")
    ax2.set_ylabel("Stored (MiB)")
    ax2.set_ylim(0, 560)
    ax2.spines["top"].set_visible(False)
    ax2.tick_params(labelsize=6.2)
    clean(ax)
    lines = ax.get_lines()[:1] + ax2.get_lines()[:2]
    ax.legend(lines, [line.get_label() for line in lines], loc="lower left", fontsize=5.2,
              handlelength=1.4)
    ax.text(0.03, 0.94, "(b)", transform=ax.transAxes, fontsize=8, color=GREY)

    fig.tight_layout(pad=0.3, w_pad=0.9)
    fig.savefig(OUT / "Fig13.pdf")
    fig.savefig(OUT / "Fig13.png", dpi=400)
    plt.close(fig)


def main() -> None:
    fig_sensitivity()
    fig_tradeoff()
    fig_churn()


if __name__ == "__main__":
    main()
