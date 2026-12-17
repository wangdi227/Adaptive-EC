"""Fig. 10: actual storage consumption in bytes, not amplification.

Per-block bytes the network keeps, including Adaptive-EC metadata
(shard headers, 16 B tags, one descriptor per group) on top of the coded payload.
"""
import numpy as np
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt

mpl.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif"],
    "font.size": 8,
    "axes.linewidth": 0.6,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 6.6,
    "mathtext.fontset": "dejavuserif",
})

C = {
    "Adaptive-EC": "#009E73",
    "BFT-Store": "#D55E00",
    "Dynamic-EC": "#0072B2",
    "Sia": "#E69F00",
    "Storj": "#CC79A7",
    "Filecoin": "#6A3D9A",
}
M = {"Adaptive-EC": "s", "BFT-Store": "^", "Dynamic-EC": "D", "Sia": "o",
     "Storj": "v", "Filecoin": "+"}
ORDER = ["Adaptive-EC", "BFT-Store", "Dynamic-EC", "Sia", "Storj", "Filecoin"]

TAG = 16          # bytes, one fingerprint per row
HEADER = 24       # bytes, per shard
DESC = 62         # bytes per group descriptor


def k_sec(n):
    f = (n - 1) // 3
    return n - 2 * f


def amp_adaptive(n):
    return n / k_sec(n)


def amp_dynamic(n):
    """parity budget 5f/3, so the stored share is 1 + 5f/3 per k."""
    f = (n - 1) // 3
    return n / (n - 5 * f / 3)


# fixed ratios quoted in Section 4.5 for the schemes with fixed parameters
RATIO_SIA, RATIO_STORJ, RATIO_FILECOIN = 30 / 10, 80 / 29, 3.0


def total_mib(scheme, n, block):
    if scheme == "Adaptive-EC":
        payload = amp_adaptive(n) * block * 2**20
        meta = HEADER * n + TAG * k_sec(n) + DESC
        return (payload + meta) / 2**20
    if scheme == "BFT-Store":
        return amp_adaptive(n) * block
    if scheme == "Dynamic-EC":
        return amp_dynamic(n) * block
    if scheme == "Sia":
        return RATIO_SIA * block
    if scheme == "Storj":
        return RATIO_STORJ * block
    return RATIO_FILECOIN * block


blocks = np.array([1, 4, 8, 16, 32, 64, 100])
nodes = np.arange(10, 101, 5)

fig, ax = plt.subplots(1, 2, figsize=(7.1, 2.75))

for s in ORDER:
    y = [total_mib(s, 100, b) for b in blocks]
    ax[0].plot(blocks, y, color=C[s], marker=M[s], ms=3.4, lw=1.0,
               ls="--" if s == "Filecoin" else "-",
               mfc="none" if s in ("BFT-Store", "Sia", "Storj") else C[s],
               label=s)
    y2 = [total_mib(s, n, 50) for n in nodes]
    ax[1].plot(nodes, y2, color=C[s], marker=M[s], ms=3.0, lw=1.0,
               ls="--" if s == "Filecoin" else "-",
               markevery=4, mfc="none" if s in ("BFT-Store", "Sia", "Storj") else C[s])

ax[0].set_xlabel("block size (MiB)")
ax[0].set_ylabel("bytes stored per block (MiB)")
ax[1].set_xlabel("node count")
ax[1].set_ylabel("bytes stored per block (MiB)")

for a in ax:
    a.grid(axis="y", color="0.9", lw=0.5)
    a.set_axisbelow(True)
    for sp in ("top", "right"):
        a.spines[sp].set_visible(False)
    a.tick_params(direction="out", length=2.2, width=0.6)

ax[0].set_title("(a)", loc="left", fontsize=7.0, pad=2)
ax[1].set_title("(b)", loc="left", fontsize=7.0, pad=2)

handles, labels = ax[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="upper center", ncol=6,
           frameon=False, bbox_to_anchor=(0.5, 1.0),
           handlelength=1.2, columnspacing=1.1, handletextpad=0.4)

fig.tight_layout(rect=(0, 0, 1, 0.9), w_pad=1.6)

for ext in ("pdf", "png"):
    fig.savefig(f"../paper/work/Fig7.{ext}", dpi=300, bbox_inches="tight")

print("overheads per block, bytes")
for n in (16, 100):
    k = k_sec(n)
    print(f"n={n} k={k} header={HEADER*n} tags={TAG*k} desc={DESC} "
          f"sum={HEADER*n + TAG*k + DESC}")
print("ratios at n=100:", {s: round(total_mib(s, 100, 50), 3) for s in ORDER})
