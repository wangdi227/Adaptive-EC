"""Storage against the traffic of recovering one block, as k sweeps [2, k_sec].

Alternative to the storage-versus-repair framing of Section 4.6.  For a block of
size S on n nodes, storage is n*S/k bytes.  Recovering the block means collecting
k shards, which is S bytes whatever k is.  Only a shard that has to be rebuilt on
the way, because its holder is gone and the margin has to be restored, adds
(1 + A') * s, with s = S/k and A' the amplification of the child group.

Reads results/storage_tradeoff.csv only for the node count and block size; every
quantity is recomputed here from the model.
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from model import MIB, adaptive_k, k_security_bound  # noqa: E402

OUT = HERE / "figures_tradeoff"
OUT.mkdir(exist_ok=True)

N_NODES = 50
BLOCK_MIB = 100.0
K_MIN = 2

BLUE = "#0072B2"
GREEN = "#009E73"
GREY = "#555555"

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["DejaVu Serif"],
        "font.size": 8,
        "axes.labelsize": 8,
        "legend.fontsize": 6.2,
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


def sweep() -> list[dict[str, float]]:
    block_bytes = int(BLOCK_MIB * MIB)
    k_sec = k_security_bound(N_NODES)
    child_nodes = N_NODES - 1
    rows: list[dict[str, float]] = []
    for k in range(K_MIN, k_sec + 1):
        shard_bytes = math.ceil(block_bytes / k)
        shard_mib = shard_bytes / MIB
        child_k = min(k_security_bound(child_nodes), adaptive_k(child_nodes, shard_bytes))
        child_amp = child_nodes / child_k
        stored = N_NODES * shard_mib
        read_plain = BLOCK_MIB
        read_rebuild = (k - 1) * shard_mib + (1.0 + child_amp) * shard_mib
        rows.append(
            {
                "k": k,
                "shard_mib": shard_mib,
                "child_k": child_k,
                "child_amp": child_amp,
                "stored_mib": stored,
                "read_plain_mib": read_plain,
                "read_rebuild_mib": read_rebuild,
                "parity_margin": (N_NODES - k) / N_NODES,
                "stored_over_read_plain": stored / read_plain,
                "stored_over_read_rebuild": stored / read_rebuild,
            }
        )
    return rows


def figure(rows: list[dict[str, float]]) -> None:
    ks = [row["k"] for row in rows]
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.5))

    ax = axes[0]
    ax.plot(ks, [row["stored_mib"] for row in rows], color=BLUE, lw=1.4,
            label=r"Stored, $nS/k$")
    ax.plot(ks, [row["read_rebuild_mib"] for row in rows], color=GREEN, lw=1.2,
            ls=(0, (3.5, 1.6)), marker="s", ms=2.8,
            label="Recovery, one shard rebuilt")
    ax.plot(ks, [row["read_plain_mib"] for row in rows], color=GREY, lw=1.0,
            ls=(0, (1.2, 1.4)),
            label="Recovery, no rebuild")
    ax.set_yscale("log")
    ax.set_xlabel(r"Data shards $k$ ($n=50$)")
    ax.set_ylabel("Bytes per 100 MiB block (MiB)")
    ax.set_xlim(K_MIN - 0.4, ks[-1] + 0.6)
    ax.set_xlim(K_MIN - 0.4, ks[-1] + 1.6)
    ax.set_xticks([2, 4, 6, 8, 10, 12, 14, 16, 18])
    ax.set_ylim(60, 4000)
    ax.axvline(ks[-1], color=GREY, lw=0.7, ls=":")
    ax.legend(loc="upper right", handlelength=2.2, labelspacing=0.35,
              borderaxespad=0.2)
    ax.text(0.04, 0.06, "(a)", transform=ax.transAxes, fontsize=8, color=GREY)

    ax = axes[1]
    ax.plot(ks, [row["stored_over_read_plain"] for row in rows], color=BLUE,
            lw=1.3, label="Read without rebuild")
    ax.plot(ks, [row["stored_over_read_rebuild"] for row in rows], color=GREEN,
            lw=1.2, ls=(0, (3.5, 1.6)), marker="s", ms=2.8,
            label="Read with one rebuild")
    ax.set_yscale("log")
    ax.set_xlabel(r"Data shards $k$ ($n=50$)")
    ax.set_ylabel("Stored / recovered bytes")
    ax.set_xlim(K_MIN - 0.4, ks[-1] + 1.6)
    ax.set_xticks([2, 4, 6, 8, 10, 12, 14, 16, 18])
    ax.set_yticks([2, 3, 5, 10, 20])
    ax.set_yticklabels(["2", "3", "5", "10", "20"])
    ax.axvline(ks[-1], color=GREY, lw=0.7, ls=":")
    ax.legend(loc="upper right", handlelength=2.2, labelspacing=0.35,
              borderaxespad=0.2)
    ax.text(0.04, 0.06, "(b)", transform=ax.transAxes, fontsize=8, color=GREY)

    for axis in axes:
        axis.spines["top"].set_visible(False)
        axis.spines["right"].set_visible(False)
        axis.tick_params(direction="out", pad=1.5)

    import matplotlib.ticker as mticker

    for axis in axes:
        axis.yaxis.set_minor_locator(mticker.NullLocator())
        axis.yaxis.set_minor_formatter(mticker.NullFormatter())

    fig.tight_layout(pad=0.25, w_pad=2.2)
    fig.savefig(OUT / "Fig_tradeoff_blockrecovery.pdf")
    fig.savefig(OUT / "Fig_tradeoff_blockrecovery.png", dpi=400)
    plt.close(fig)


def main() -> None:
    rows = sweep()
    with (OUT / "tradeoff_blockrecovery.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    figure(rows)
    for row in rows:
        print(
            "k=%2d stored=%7.1f read=%6.1f rebuild=%7.1f ratio=%5.2f/%5.2f"
            % (
                row["k"],
                row["stored_mib"],
                row["read_plain_mib"],
                row["read_rebuild_mib"],
                row["stored_over_read_plain"],
                row["stored_over_read_rebuild"],
            )
        )


if __name__ == "__main__":
    main()
