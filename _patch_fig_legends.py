"""Rewrite fig_sensitivity and fig_tradeoff with clean legends."""

import pathlib

p = pathlib.Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\code\make_revision_figures.py")
src = p.read_text(encoding="utf-8")

start = src.index("def fig_sensitivity() -> None:")
end = src.index("def fig_churn() -> None:")

new = '''def fig_sensitivity() -> None:
    df = pd.read_csv(RESULTS / "sensitivity_summary.csv")
    fig, axes = plt.subplots(1, 2, figsize=(3.4, 2.3))

    ax = axes[0]
    handles = []
    for node_count, style, marker in ((50, (0, (3, 2)), "o"), (100, "-", "s")):
        part = df[(df.axis == "w") & (df.node_count == node_count) & (np.isclose(df.block_mib, 100.0))]
        h, = ax.plot(part.axis_value, part.s_star_mib, color=BLUE, ls=style, marker=marker,
                     ms=2.4, lw=1.0, label=rf"$n={node_count}$")
        handles.append(h)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel("Pipeline width $w$")
    ax.set_ylabel(r"Crossover $S^{*}$ (MiB)")
    ax.set_xticks([1, 2, 4, 8])
    ax.set_xticklabels(["1", "2", "4", "8"])
    clean(ax)
    ax.legend(handles=handles, loc="lower left", fontsize=5.6, handlelength=1.8,
              borderaxespad=0.3, labelspacing=0.3)
    ax.text(0.04, 0.9, "(a)", transform=ax.transAxes, fontsize=6.6, color=GREY)

    ax = axes[1]
    handles = []
    for node_count, style, marker in ((50, (0, (3, 2)), "s"), (100, "-", "o")):
        part = df[(df.axis == "rtt_ms") & (df.node_count == node_count) & (np.isclose(df.block_mib, 100.0))]
        h, = ax.plot(part.axis_value, part.s_star_mib, color=ORANGE, ls=style, marker=marker,
                     ms=2.4, lw=1.0, label=rf"$n={node_count}$")
        handles.append(h)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Round-trip time (ms)")
    ax.set_ylabel(r"Crossover $S^{*}$ (MiB)")
    ax.set_xticks([10, 50, 100, 200])
    ax.set_xticklabels(["10", "50", "100", "200"])
    clean(ax)
    ax.legend(handles=handles, loc="upper left", fontsize=5.6, handlelength=1.8,
              borderaxespad=0.3, labelspacing=0.3)
    ax.text(0.55, 0.9, "(b)", transform=ax.transAxes, fontsize=6.6, color=GREY)
    from matplotlib.ticker import NullFormatter, NullLocator
    ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_minor_formatter(NullFormatter())

    fig.tight_layout(pad=0.3, w_pad=0.8)
    fig.savefig(OUT / "Fig11.pdf")
    fig.savefig(OUT / "Fig11.png", dpi=400)
    plt.close(fig)


def fig_tradeoff() -> None:
    df = pd.read_csv(RESULTS / "storage_tradeoff.csv")
    fig, axes = plt.subplots(1, 2, figsize=(3.5, 2.35))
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
    ax2.tick_params(labelsize=6.0, pad=1.2)
    for axis in (ax, ax2):
        axis.axvline(chosen_k, color=GREY, lw=0.7, ls=":")
    ax.text(chosen_k - 0.5, 21.0, rf"$k^{{*}}={int(chosen_k)}$", fontsize=6.3, color=GREY, ha="right")
    clean(ax)
    ax.legend([h1, h2], [h1.get_label(), h2.get_label()], loc="upper right",
              fontsize=5.5, handlelength=1.7, borderaxespad=0.25, labelspacing=0.3)
    ax.text(0.06, 0.9, "(a)", transform=ax.transAxes, fontsize=6.6, color=GREY)

    ax = axes[1]
    ax.plot(df.k, df.cost_over_min, color=ORANGE, marker="o", ms=2.0, lw=1.1)
    ax.set_yscale("log")
    ax.set_xlabel("Data shards $k$")
    ax.set_ylabel(r"Cost $E(k)/E(k^{\\ast})$")
    ax.set_xlim(2, 18.6)
    ax.axvline(chosen_k, color=GREY, lw=0.7, ls=":")
    clean(ax)
    ax.text(0.06, 0.9, "(b)", transform=ax.transAxes, fontsize=6.6, color=GREY)

    fig.tight_layout(pad=0.25, w_pad=1.1)
    fig.savefig(OUT / "Fig12.pdf")
    fig.savefig(OUT / "Fig12.png", dpi=400)
    plt.close(fig)


'''

p.write_text(src[:start] + new + src[end:], encoding="utf-8")
print("patched")
