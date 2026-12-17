"""Create split, renamed figures without overwriting the original figures."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from plot_results import configure_style


MIB = 1024 * 1024

SCALING_METHODS = [
    "Tree-shaped Adaptive-EC",
    "Dynamic-EC (middle risk)",
    "BFT-Store",
    "Sia (10/30)",
    "Storj (29/80)",
    "Filecoin (3 replicas, no PoRep)",
]
SCALING_LABELS = {
    "Tree-shaped Adaptive-EC": "Adaptive-EC",
    "Dynamic-EC (middle risk)": "Dynamic-EC (middle risk)",
    "BFT-Store": "BFT-Store",
    "Sia (10/30)": "Sia",
    "Storj (29/80)": "Storj",
    "Filecoin (3 replicas, no PoRep)": "Filecoin (3 replicas, no PoRep)",
}
COLORS = {
    "Tree-shaped Adaptive-EC": "#009E73",
    "Dynamic-EC (middle risk)": "#CC79A7",
    "BFT-Store": "#D55E00",
    "Sia (10/30)": "#0072B2",
    "Storj (29/80)": "#E69F00",
    "Filecoin (3 replicas, no PoRep)": "#6A3D9A",
}
MARKERS = {
    "Tree-shaped Adaptive-EC": "s",
    "Dynamic-EC (middle risk)": "D",
    "BFT-Store": "^",
    "Sia (10/30)": "o",
    "Storj (29/80)": "v",
    "Filecoin (3 replicas, no PoRep)": "P",
}
STYLES = {
    "Tree-shaped Adaptive-EC": "-",
    "Dynamic-EC (middle risk)": ":",
    "BFT-Store": "-.",
    "Sia (10/30)": "--",
    "Storj (29/80)": (0, (5, 1)),
    "Filecoin (3 replicas, no PoRep)": (0, (3, 1, 1, 1)),
}

CHURN_METHODS = [
    "Adaptive-EC tree (unbounded)",
    "Adaptive-EC tree (Dmax=2)",
    "BFT-Store",
    "Dynamic-EC (middle risk)",
]
CHURN_LABELS = {
    "Adaptive-EC tree (unbounded)": "Adaptive-EC (unbounded)",
    "Adaptive-EC tree (Dmax=2)": "Adaptive-EC (Dmax=2)",
    "BFT-Store": "BFT-Store",
    "Dynamic-EC (middle risk)": "Dynamic-EC (middle risk)",
}
CHURN_COLORS = {
    "Adaptive-EC tree (unbounded)": "#0072B2",
    "Adaptive-EC tree (Dmax=2)": "#009E73",
    "BFT-Store": "#D55E00",
    "Dynamic-EC (middle risk)": "#CC79A7",
}
CHURN_MARKERS = {
    "Adaptive-EC tree (unbounded)": "o",
    "Adaptive-EC tree (Dmax=2)": "s",
    "BFT-Store": "^",
    "Dynamic-EC (middle risk)": "D",
}
CHURN_STYLES = {
    "Adaptive-EC tree (unbounded)": "-",
    "Adaptive-EC tree (Dmax=2)": "--",
    "BFT-Store": "-.",
    "Dynamic-EC (middle risk)": ":",
}


def _save(fig, output_dir: Path, filename: str) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = output_dir / filename
    fig.savefig(stem.with_suffix(".pdf"), bbox_inches="tight")
    fig.savefig(stem.with_suffix(".png"), dpi=600, bbox_inches="tight")
    plt.close(fig)


def _legend(fig, ax, *, ncol: int = 3, top: float = 1.02) -> None:
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, top),
        ncol=ncol,
        frameon=False,
    )


def _scaling_panel(
    ax,
    summary: pd.DataFrame,
    *,
    sweep: str,
    metric: str,
    title: str,
    ylabel: str,
    log_y: bool = False,
    scale: float = 1.0,
) -> None:
    data = summary[
        (summary["sweep"] == sweep) & (summary["metric"] == metric)
    ]
    x_field = "block_size_mib" if sweep == "block_size" else "node_count"
    for method in SCALING_METHODS:
        group = data[data["method"] == method].sort_values(x_field)
        x = group[x_field].to_numpy(dtype=float)
        y = group["mean"].to_numpy(dtype=float) / scale
        low = group["ci95_low"].to_numpy(dtype=float) / scale
        high = group["ci95_high"].to_numpy(dtype=float) / scale
        ax.plot(
            x,
            y,
            color=COLORS[method],
            marker=MARKERS[method],
            linestyle=STYLES[method],
            linewidth=1.3,
            markersize=3.5,
            label=SCALING_LABELS[method],
        )
        # if not np.allclose(low, high):
        #     ax.fill_between(x, low, high, color=COLORS[method], alpha=0.08)
    ax.set_xlabel(
        "Logical block size (MiB)" if sweep == "block_size" else "Node count n"
    )
    ax.set_ylabel(ylabel)
    ax.set_title(title, loc="left")
    if log_y:
        ax.set_yscale("log")
    ax.grid(axis="y", color="#D9D9D9", linewidth=0.5, alpha=0.7)


def _scaling_pair(
    summary: pd.DataFrame,
    output_dir: Path,
    *,
    filename: str,
    metric: str,
    ylabel: str,
    left_title: str,
    right_title: str,
    log_y: bool,
) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 2.9))
    _scaling_panel(
        axes[0],
        summary,
        sweep="block_size",
        metric=metric,
        title=left_title,
        ylabel=ylabel,
        log_y=log_y,
    )
    _scaling_panel(
        axes[1],
        summary,
        sweep="node_count",
        metric=metric,
        title=right_title,
        ylabel=ylabel,
        log_y=log_y,
    )
    _legend(fig, axes[0], top=1)
    fig.tight_layout(rect=(0, 0, 1, 0.82), w_pad=1.4)
    _save(fig, output_dir, filename)


def plot_figure1_split(summary: pd.DataFrame, output_dir: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(7.15, 2.9))
    _scaling_panel(
        axes[0],
        summary,
        sweep="block_size",
        metric="storage_amplification",
        title="(a) Amplification vs block size",
        ylabel="Storage amplification (x logical size)",
    )
    #axes[0].set_title("(a) Amplification vs block size", y=-0.6, fontsize=8)
    _scaling_panel(
        axes[1],
        summary,
        sweep="block_size",
        metric="storage_bytes",
        title="(b) Stored data vs block size",
        ylabel="Stored data (MiB)",
        scale=MIB,
    )
    #axes[1].set_title("(b) Stored data vs block size", y=-0.6, fontsize=8)
    _scaling_panel(
        axes[2],
        summary,
        sweep="node_count",
        metric="storage_capacity_blocks",
        title="(c) Capacity vs node count",
        ylabel="Usable logical capacity (GiB)",
        scale=1024 / 50,
    )
    #axes[2].set_title("(c) Capacity vs node count", y=-0.6, fontsize=8)

    _legend(fig, axes[0], top=1)
    fig.tight_layout(rect=(0, 0, 1, 0.82), w_pad=0.9)
    _save(fig, output_dir, "fig1a_storage_metrics")

    _scaling_pair(
        summary,
        output_dir,
        filename="fig1b_write_latency",
        metric="write_latency_ms",
        ylabel="Write latency (ms)",
        left_title="(a) Comparison under different block sizes",
        right_title="(b) Comparison under different node counts",
        log_y=True,
    )
    _scaling_pair(
        summary,
        output_dir,
        filename="fig1c_read_latency",
        metric="read_latency_ms",
        ylabel="Read latency (ms)",
        left_title="(a)  Comparison under different block sizes",
        right_title="(b)  Comparison under different node counts",
        log_y=True,
    )


def plot_figure2_split(summary: pd.DataFrame, output_dir: Path) -> None:
    for metric, sweep, filename, title, ylabel, log_y in (
        (
            "data_fragments",
            "block_size",
            "fig2a_encoding_parameter",
            "Encoding parameter vs block size (n=100)",
            "Data fragments k",
            False,
        ),
        (
            "storage_amplification",
            "node_count",
            "fig2b_storage_overhead_scale",
            "Storage overhead vs node count (50 MiB)",
            "Storage amplification (stored / logical)",
            False,
        ),
    ):
        fig, ax = plt.subplots(figsize=(7.15, 3.05))
        _scaling_panel(
            ax,
            summary,
            sweep=sweep,
            metric=metric,
            title=title,
            ylabel=ylabel,
            log_y=log_y,
        )
        _legend(fig, ax, top=1)
        fig.tight_layout(rect=(0, 0, 1, 0.82))
        _save(fig, output_dir, filename)

    _scaling_pair(
        summary,
        output_dir,
        filename="fig2c_repair_latency",
        metric="repair_latency_ms",
        ylabel="Repair latency (ms)",
        left_title="A  Block-size sweep (n=100)",
        right_title="B  Node-count sweep (50 MiB)",
        log_y=True,
    )

    fig, axes = plt.subplots(1, 2, figsize=(7.15, 2.9))
    for ax, metric, title, ylabel in (
        (
            axes[0],
            "write_throughput_mib_s",
            "A  Write throughput vs node count",
            "Write throughput (MiB/s)",
        ),
        (
            axes[1],
            "read_throughput_mib_s",
            "B  Read throughput vs node count",
            "Read throughput (MiB/s)",
        ),
    ):
        _scaling_panel(
            ax,
            summary,
            sweep="node_count",
            metric=metric,
            title=title,
            ylabel=ylabel,
        )
    _legend(fig, axes[0], top=1)
    fig.tight_layout(rect=(0, 0, 1, 0.82), w_pad=1.4)
    _save(fig, output_dir, "fig2d_throughput")


def _endpoint_pair(
    summary: pd.DataFrame,
    output_dir: Path,
    *,
    mode: str,
    scope: str,
    title: str,
    filename: str,
) -> None:
    methods = [
        "Adaptive-EC tree repair",
        "BFT-Store",
        "Dynamic-EC (middle risk)",
    ]
    labels = {
        methods[0]: "Adaptive-EC",
        methods[1]: "BFT-Store",
        methods[2]: "Dynamic-EC (middle risk)",
    }
    colors = {
        methods[0]: "#009E73",
        methods[1]: "#D55E00",
        methods[2]: "#CC79A7",
    }
    markers = {methods[0]: "s", methods[1]: "^", methods[2]: "D"}
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 2.9))
    for ax, metric, scale, ylabel, panel in (
        (axes[0], "latency_ms", 1.0, "Latency (ms)", "(a) Time to repair"),
        (axes[1], "network_bytes", MIB, "TCP payload (MiB)", "(b) Data transferred"),
    ):
        data = summary[
            (summary["failure_mode"] == mode)
            & (summary["metric"] == metric)
            & (summary["comparison_scope"] == scope)
        ]
        for method in methods:
            group = data[data["method"] == method].sort_values(
                "block_size_mib"
            )
            x = group["block_size_mib"].to_numpy(dtype=float)
            y = group["mean"].to_numpy(dtype=float) / scale
            low = group["ci95_low"].to_numpy(dtype=float) / scale
            high = group["ci95_high"].to_numpy(dtype=float) / scale
            axes_style = "-" if method == methods[0] else (
                "-." if method == methods[1] else ":"
            )
            ax.plot(
                x,
                y,
                color=colors[method],
                marker=markers[method],
                linestyle=axes_style,
                linewidth=1.4,
                markersize=4,
                label=labels[method],
            )
            # ax.fill_between(x, low, high, color=colors[method], alpha=0.12)
        ax.set_title(panel, loc="left")
        ax.set_xlabel("Logical block size (MiB)")
        ax.set_ylabel(ylabel)
        ax.set_xticks([1, 4, 8])
        ax.grid(axis="y", color="#D9D9D9", linewidth=0.5, alpha=0.7)
    fig.suptitle(title, y=0.84, fontsize=9)
    _legend(fig, axes[0], top=0.8)
    fig.tight_layout(rect=(0, 0, 1, 0.78), w_pad=1.4)
    _save(fig, output_dir, filename)


def plot_figure3_split(summary: pd.DataFrame, output_dir: Path) -> None:
    _endpoint_pair(
        summary,
        output_dir,
        mode="initial_write",
        scope="initial permissioned write",
        title="Initial write",
        filename="fig3a_initial_write",
    )
    _endpoint_pair(
        summary,
        output_dir,
        mode="graceful",
        scope="shrinking permissioned membership",
        title="",
        filename="fig3b_graceful_repair",
    )
    _endpoint_pair(
        summary,
        output_dir,
        mode="abrupt",
        scope="shrinking permissioned membership",
        title="",
        filename="fig3c_abrupt_repair",
    )


def _churn_panel(
    ax,
    summary: pd.DataFrame,
    *,
    metric: str,
    title: str,
    ylabel: str,
    scale: float = 1.0,
    mode: str = "graceful",
    log_y: bool = False,
) -> None:
    data = summary[
        (summary["failure_mode"] == mode) & (summary["metric"] == metric)
    ]
    for method in CHURN_METHODS:
        group = data[data["method"] == method].sort_values("exit_fraction")
        x = group["exit_fraction"].to_numpy(dtype=float) * 100
        y = group["mean"].to_numpy(dtype=float) / scale
        low = group["ci95_low"].to_numpy(dtype=float) / scale
        high = group["ci95_high"].to_numpy(dtype=float) / scale
        valid = np.isfinite(y)
        if log_y:
            valid &= y > 0
        ax.plot(
            x[valid],
            y[valid],
            color=CHURN_COLORS[method],
            marker=CHURN_MARKERS[method],
            linestyle=CHURN_STYLES[method],
            linewidth=1.3,
            markersize=3.4,
            label=CHURN_LABELS[method],
        )
        band = valid & np.isfinite(low) & np.isfinite(high)
        # if band.any() and not np.allclose(low[band], high[band]):
        #     ax.fill_between(
        #         x[band],
        #         low[band],
        #         high[band],
        #         color=CHURN_COLORS[method],
        #         alpha=0.1,
        #     )
    ax.set_xlabel("Departed nodes (%)")
    ax.set_ylabel(ylabel)
    ax.set_title(title, loc="left")
    if log_y:
        ax.set_yscale("log")
    ax.grid(axis="y", color="#D9D9D9", linewidth=0.5, alpha=0.7)


def _churn_pair(
    summary: pd.DataFrame,
    output_dir: Path,
    *,
    filename: str,
    panels: tuple[tuple[str, str, str, float, bool], ...],
) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 2.9))
    for ax, (metric, title, ylabel, scale, log_y) in zip(axes, panels):
        _churn_panel(
            ax,
            summary,
            metric=metric,
            title=title,
            ylabel=ylabel,
            scale=scale,
            log_y=log_y,
        )
    _legend(fig, axes[0], ncol=2, top=1)
    fig.tight_layout(rect=(0, 0, 1, 0.82), w_pad=1.4)
    _save(fig, output_dir, filename)


def plot_figure7_split(summary: pd.DataFrame, output_dir: Path) -> None:
    _churn_pair(
        summary,
        output_dir,
        filename="fig7a_storage_tradeoffs",
        panels=(
            (
                "storage_amplification",
                "A  Storage overhead",
                "Storage amplification (stored / logical)",
                1.0,
                False,
            ),
            (
                "storage_bytes",
                "B  Active storage footprint",
                "Stored data (MiB)",
                MIB,
                False,
            ),
        ),
    )
    _churn_pair(
        summary,
        output_dir,
        filename="fig7b_latency_tradeoffs",
        panels=(
            (
                "repair_latency_ms",
                "A  Repair/write latency",
                "Latency per departure event (ms)",
                1.0,
                True,
            ),
            (
                "read_latency_p95_ms",
                "B  Ledger-read latency",
                "Read latency, p95 (ms)",
                1.0,
                False,
            ),
        ),
    )
    _churn_pair(
        summary,
        output_dir,
        filename="fig7c_repair_and_fragment_growth",
        panels=(
            (
                "repair_network_bytes_cumulative",
                "A  Cumulative repair traffic",
                "Cumulative repair traffic (MiB)",
                MIB,
                False,
            ),
            (
                "active_fragment_count",
                "B  Active fragment growth",
                "Active fragment count",
                1.0,
                True,
            ),
        ),
    )


def plot_repair_traffic_revised(
    summary: pd.DataFrame,
    output_dir: Path,
) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 2.9), sharey=True)
    for ax, mode, title in (
        (axes[0], "graceful", "A  Graceful departure"),
        (axes[1], "abrupt", "B  Abrupt failure"),
    ):
        _churn_panel(
            ax,
            summary,
            metric="repair_network_bytes_cumulative",
            title=title,
            ylabel="Cumulative repair traffic (MiB)",
            scale=MIB,
            mode=mode,
        )
    _legend(fig, axes[0], ncol=2, top=1)
    fig.tight_layout(rect=(0, 0, 1, 0.82), w_pad=1.4)
    _save(fig, output_dir, "fig5_repair_traffic_revised")


def plot_original_churn_revised(
    summary: pd.DataFrame,
    output_dir: Path,
) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(7.15, 4.55))
    panels = (
        ("storage_bytes", MIB, "A  Stored data", "Stored data (MiB)", False),
        (
            "repair_latency_ms",
            1.0,
            "B  Mean repair latency per exit",
            "Repair latency (ms)",
            True,
        ),
        (
            "read_latency_ms",
            1.0,
            "C  Retrieval latency",
            "Read latency (ms)",
            True,
        ),
        (
            "read_success",
            0.01,
            "D  Retrieval availability",
            "Successful retrievals (%)",
            False,
        ),
    )
    for ax, (metric, scale, title, ylabel, log_y) in zip(axes.flat, panels):
        data = summary[summary["metric"] == metric]
        for method in SCALING_METHODS:
            group = data[data["method"] == method].sort_values(
                "exit_fraction"
            )
            x = group["exit_fraction"].to_numpy(dtype=float) * 100
            y = group["mean"].to_numpy(dtype=float) / scale
            low = group["ci95_low"].to_numpy(dtype=float) / scale
            high = group["ci95_high"].to_numpy(dtype=float) / scale
            valid = np.isfinite(y)
            assumption_step = False
            if log_y:
                valid &= y > 0
            if metric == "read_success" and method.startswith("Storj"):
                x, y = np.array([0, 20, 20, 80]), np.array([100, 100, 0, 0])
                valid = np.ones(4, dtype=bool)
                assumption_step = True
            elif metric == "read_success" and method.startswith("Sia"):
                x, y = np.array([0, 65, 65, 80]), np.array([100, 100, 0, 0])
                valid = np.ones(4, dtype=bool)
                assumption_step = True
            ax.plot(
                x[valid],
                y[valid],
                color=COLORS[method],
                marker=MARKERS[method],
                linestyle=STYLES[method],
                linewidth=1.15,
                markersize=3.2,
                label=SCALING_LABELS[method],
            )
            if assumption_step:
                continue
            band = valid & np.isfinite(low) & np.isfinite(high)
            # if band.any() and not np.allclose(low[band], high[band]):
            #     ax.fill_between(
            #         x[band],
            #         low[band],
            #         high[band],
            #         color=COLORS[method],
            #         alpha=0.08,
            #     )
        ax.set_title(title, loc="left")
        ax.set_xlabel("Nodes exited from initial n=50 (%)")
        ax.set_ylabel(ylabel)
        ax.set_xlim(0, 80)
        if metric == "read_success":
            ax.set_ylim(-3, 103)
        if log_y:
            ax.set_yscale("log")
        ax.grid(axis="y", color="#D9D9D9", linewidth=0.5, alpha=0.7)
    _legend(fig, axes[0, 0], top=1)
    fig.tight_layout(rect=(0, 0, 1, 0.88), h_pad=1.3, w_pad=1.15)
    _save(fig, output_dir, "fig6_original_churn_revised")


def plot_byzantine_revised(
    summary: pd.DataFrame,
    output_dir: Path,
) -> None:
    method = "Adaptive-EC tree (Dmax=2) + fingerprint"
    success = summary[
        (summary["method"] == method)
        & (summary["metric"] == "success_rate")
    ].sort_values("corrupt_fraction")
    rejected = summary[
        (summary["method"] == method)
        & (summary["metric"] == "rejected_fragments")
    ].sort_values("corrupt_fraction")
    x = success["corrupt_fraction"].to_numpy(dtype=float) * 100
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 2.9))
    axes[0].step(
        x,
        success["mean"].to_numpy(dtype=float) * 100,
        where="post",
        color="#009E73",
        marker="s",
        linewidth=1.4,
        label="Adaptive-EC (Dmax=2)",
    )
    axes[1].errorbar(
        x,
        rejected["mean"],
        yerr=np.vstack(
            [
                rejected["mean"] - rejected["ci95_low"],
                rejected["ci95_high"] - rejected["mean"],
            ]
        ),
        color="#009E73",
        marker="s",
        linestyle="--",
        capsize=2.5,
        linewidth=1.4,
        label="Adaptive-EC (Dmax=2)",
    )
    axes[0].set_ylim(-3, 103)
    axes[0].set_ylabel("End-to-end BFT success (%)")
    axes[0].set_title("A  Retrieval and consensus success", loc="left")
    axes[1].set_ylabel("Rejected fragments per ledger read")
    axes[1].set_title("B  Fingerprint verification work", loc="left")
    for ax in axes:
        ax.set_xlabel("Corrupt storage nodes among 12 active nodes (%)")
        ax.set_xticks([0, 8.3, 16.7, 25, 33.3, 41.7, 50])
        ax.axvspan(100 / 3, 50, color="#E8E8E8", alpha=0.55, zorder=0)
        ax.axvline(
            100 / 3,
            color="#333333",
            linestyle="-.",
            linewidth=1.0,
            label="Strict BFT cutoff (33.3%)",
        )
        ax.grid(axis="y", color="#D9D9D9", linewidth=0.5, alpha=0.7)
    _legend(fig, axes[0], ncol=2, top=1)
    fig.tight_layout(rect=(0, 0, 1, 0.82), w_pad=1.4)
    _save(fig, output_dir, "fig8_byzantine_revised")


def plot_byzantine_systems_revised(
    summary: pd.DataFrame,
    output_dir: Path,
) -> None:
    colors = {
        "Tree-shaped Adaptive-EC": "#009E73",
        "BFT-Store": "#D55E00",
        "Sia (10/30)": "#0072B2",
        "Storj (29/80)": "#E69F00",
        "Filecoin (reported 20% assumption)": "#6A3D9A",
    }
    markers = {
        "Tree-shaped Adaptive-EC": "s",
        "BFT-Store": "^",
        "Sia (10/30)": "o",
        "Storj (29/80)": "v",
        "Filecoin (reported 20% assumption)": "P",
    }
    labels = {
        **SCALING_LABELS,
        "Filecoin (reported 20% assumption)": (
            "Filecoin"
        ),
    }
    fig, ax = plt.subplots(figsize=(3.5, 2.8))
    for method in summary["method"].drop_duplicates():
        group = summary[summary["method"] == method].sort_values(
            "corrupt_fraction"
        )
        x = group["corrupt_fraction"].to_numpy(dtype=float) * 100
        y = group["mean"].to_numpy(dtype=float) * 100
        if method in ("Tree-shaped Adaptive-EC", "BFT-Store"):
            if method == "Tree-shaped Adaptive-EC":
                ax.plot(
                    [0, 100 / 3, 100 / 3, 50],
                    [100, 100, 0, 0],
                    color=colors[method],
                    linestyle=STYLES[method],
                    marker=markers[method], 
                    linewidth=1.35,
                    label=labels[method],
                )
                ax.scatter(x, y, color=colors[method], marker=markers[method], s=18)
            elif method == "BFT-Store":
                ax.plot(
                    [0+2.5,5+2.5, 10+2.5,15+2.5,20+2.5,25+2.5,30+2.5,100 / 3, 100 / 3, 100 / 3 +2.5, 50-2.5],
                    [100, 100, 100, 100, 100, 100, 100,100, 0,0, 0],
                    color=colors[method],
                    linestyle=STYLES[method],
                    marker=markers[method], 
                    linewidth=1.35,
                    label=labels[method],
                )
                ax.scatter(x, y, color=colors[method], marker=markers[method], s=18)
        elif method == "Filecoin (reported 20% assumption)":
            ax.plot(
                [0, 20, 20, 50],
                [100, 100, 0, 0],
                color=colors[method],
                linestyle=(0, (3, 1, 1, 1)),
                linewidth=1.35,
                label=labels[method],
            )
            ax.scatter(x, y, color=colors[method], marker=markers[method], s=18)
        else:
            ax.plot(
                x,
                y,
                color=colors[method],
                marker=markers[method],
                linewidth=1.35,
                label=labels[method],
            )
            # ax.fill_between(
            #     x,
            #     group["ci95_low"].to_numpy(dtype=float) * 100,
            #     group["ci95_high"].to_numpy(dtype=float) * 100,
            #     color=colors[method],
            #     alpha=0.1,
            # )
    ax.set_ylim(-3, 103)
    ax.set_xlim(0, 50)
    ax.set_xlabel("Byzantine nodes among (%)")
    ax.set_ylabel("Successful retrievals (%)")
    #ax.set_title("Byzantine comparison under explicit assumptions", loc="left")
    ax.grid(axis="y", color="#D9D9D9", linewidth=0.5, alpha=0.7)
    ax.legend(ncol=1, frameon=False, loc="upper right")  # 改为右上角，单列显示
    fig.tight_layout()
    _save(fig, output_dir, "fig9_byzantine_systems_revised")


def run(results_dir: Path) -> None:
    configure_style()
    output_dir = results_dir / "figures_revised_split"
    scaling = pd.read_csv(results_dir / "scaling_summary.csv")
    endpoint = pd.read_csv(results_dir / "endpoint_summary.csv")
    churn = pd.read_csv(results_dir / "churn_summary.csv")
    original_churn = pd.read_csv(results_dir / "original_churn_summary.csv")
    byzantine = pd.read_csv(results_dir / "byzantine_summary.csv")
    byzantine_systems = pd.read_csv(
        results_dir / "byzantine_systems_summary.csv"
    )
    # plot_figure1_split(scaling, output_dir)
    # plot_figure2_split(scaling, output_dir)
    plot_figure3_split(endpoint, output_dir)
    # plot_repair_traffic_revised(churn, output_dir)
    # plot_original_churn_revised(original_churn, output_dir)
    # plot_figure7_split(churn, output_dir)
    # plot_byzantine_revised(byzantine, output_dir)
    # plot_byzantine_systems_revised(byzantine_systems, output_dir)


if __name__ == "__main__":
    run(Path(__file__).resolve().parent / "results")
