"""Redraw Fig. 1 and Fig. 3 so that the labels match Section 3.6.

Both files are drawn at their final printed size (0.9\\columnwidth), so the font
sizes below are the sizes that appear on the page.

Fig3 -- G(n,k) x d, the n shards, and the fields of a 24 B shard header.
Fig1 -- the components of one node and the ledger.
"""

from __future__ import annotations

import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

OUT = pathlib.Path(__file__).resolve().parent

TEAL = "#12897F"
ORANGE = "#E8730F"
BROWN = "#8B4A2B"
NAVY = "#2E4374"
YELLOW = "#F2B01E"
DARK = "#262626"
GREY = "#606060"
LIGHT = "#D6DEEE"

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "pdf.fonttype": 42,
        "savefig.pad_inches": 0.01,
    }
)


def cell(ax, x, y, w, h, fc, ec="white", lw=0.5, text="", tc="white", fs=5.0, weight="normal"):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=2))
    if text:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color=tc,
                fontsize=fs, fontweight=weight, zorder=3)


def box(ax, x, y, w, h, fc, text, tc="white", fs=5.0, rounding=0.03, lw=0.0, ec="none"):
    ax.add_patch(
        FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.01,rounding_size={rounding}",
                       facecolor=fc, edgecolor=ec, linewidth=lw, zorder=2)
    )
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color=tc, fontsize=fs,
            zorder=3, linespacing=1.05)


def arrow(ax, p, q, style="-|>", lw=0.5, colour=DARK, ms=3.2, ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=ms, linewidth=lw,
                                 color=colour, linestyle=ls, zorder=1, shrinkA=0, shrinkB=0))


# ----------------------------------------------------------------- Figure 3
def fig3() -> None:
    W, H = 2.96, 1.46
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")

    k, nrows = 5, 8
    cc, x0, y0 = 0.130, 0.285, 0.17
    top = y0 + nrows * cc

    for r in range(nrows):
        for c in range(k):
            x, y = x0 + c * cc, y0 + (nrows - 1 - r) * cc
            if r < k:
                if r == c:
                    cell(ax, x, y, cc, cc, TEAL, text="1", fs=5.2, weight="bold")
                else:
                    cell(ax, x, y, cc, cc, "white", ec="#CFCFCF", text="0", tc="#9E9E9E", fs=4.8)
            else:
                cell(ax, x, y, cc, cc, ORANGE, text=r"$P$", fs=4.6, tc="#2E1400")

    xr = x0 + k * cc
    ax.plot([x0, x0, xr, xr], [top + 0.03, top + 0.07, top + 0.07, top + 0.03], color=ORANGE, lw=0.6)
    ax.text((x0 + xr) / 2, top + 0.08, r"$k$", ha="center", va="bottom", fontsize=5.2, color=ORANGE)

    xl = x0 - 0.03
    ymid = y0 + (nrows - k) * cc
    ax.plot([xl, xl - 0.04, xl - 0.04, xl], [ymid, ymid, top, top], color=ORANGE, lw=0.6)
    ax.text(xl - 0.06, (ymid + top) / 2, r"$k$", ha="right", va="center", fontsize=5.2, color=ORANGE)
    ax.plot([xl, xl - 0.04, xl - 0.04, xl], [y0, y0, ymid, ymid], color=ORANGE, lw=0.6)
    ax.text(xl - 0.06, (y0 + ymid) / 2, r"$n{-}k$", ha="right", va="center", fontsize=4.9, color=ORANGE)

    vw = 0.165
    vx = 1.05
    off = 0.0  # align the input vector with the top k rows of G
    for c in range(k):
        y = y0 + (nrows - 1 - (c + off)) * cc
        cell(ax, vx, y, vw, cc, NAVY, text=rf"$d_{{{c + 1}}}$", fs=4.8)

    ax.text(1.00, (y0 + top) / 2, r"$\times$", ha="center", va="center", fontsize=6.2)
    ax.text(1.26, (y0 + top) / 2, r"$=$", ha="center", va="center", fontsize=6.2)

    sx = 1.32
    for r in range(nrows):
        y = y0 + (nrows - 1 - r) * cc
        lab = rf"$d_{{{r + 1}}}$" if r < k else rf"$c_{{{r - k + 1}}}$"
        cell(ax, sx, y, vw, cc, BROWN, text=lab, fs=4.6)

    arrow(ax, (sx + vw + 0.03, (y0 + top) / 2), (sx + vw + 0.15, (y0 + top) / 2),
          lw=1.7, colour=ORANGE, ms=6.5)

    bx, bw, hh, ph = 1.67, 0.38, 0.21, 0.25
    yb = (y0 + top) / 2 - 0.145
    cell(ax, bx, yb + ph, bw, hh, NAVY, text="header", fs=4.6, weight="bold")
    cell(ax, bx, yb, bw, ph, BROWN, text="payload", fs=4.6)

    cx, cy, cw, ch = 2.13, 0.05, 0.80, 1.26
    ax.add_patch(Rectangle((cx, cy), cw, ch, facecolor="white", edgecolor="black", linewidth=0.5, zorder=4))
    ax.text(cx + cw / 2, cy + ch - 0.11, "shard header", ha="center", va="center",
            fontsize=4.9, fontweight="bold", zorder=5)
    rows = [(r"$h$", "height", "4 B"), (r"$\ell$", "level", "1 B"), (r"$g$", "group", "16 B"),
            (r"$\rho$", "row", "1 B"), (r"$n_g,k_g$", "group size", "2 B")]
    for i, (sym, name, size) in enumerate(rows):
        y = cy + ch - 0.29 - i * 0.17
        ax.text(cx + 0.04, y, sym, ha="left", va="center", fontsize=4.8, zorder=5)
        ax.text(cx + 0.28, y, name, ha="left", va="center", fontsize=4.6, zorder=5)
        ax.text(cx + cw - 0.04, y, size, ha="right", va="center", fontsize=4.4, color=GREY, zorder=5)
    ax.plot([cx + 0.04, cx + cw - 0.04], [cy + 0.22, cy + 0.22], color=GREY, lw=0.4, zorder=5)
    ax.text(cx + 0.04, cy + 0.12, "total", ha="left", va="center", fontsize=4.8, zorder=5)
    ax.text(cx + cw - 0.04, cy + 0.12, "24 B", ha="right", va="center", fontsize=4.8, zorder=5)

    arrow(ax, (cx, yb + ph + hh / 2), (bx + bw, yb + ph + hh / 2), lw=0.5, colour="black", ms=3)

    ax.text(0.10, 0.05, r"$G(n,k)$", ha="left", va="center", fontsize=4.8, color=GREY)

    fig.savefig(OUT / "Fig3.pdf")
    fig.savefig(OUT / "Fig3.png", dpi=500)
    plt.close(fig)


# ----------------------------------------------------------------- Figure 1
def fig1() -> None:
    W, H = 2.96, 2.02
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")

    ax.add_patch(FancyBboxPatch((0.02, 0.96), 2.92, 1.04, boxstyle="round,pad=0.01,rounding_size=0.09",
                                facecolor="white", edgecolor=DARK, linewidth=0.6))
    ax.text(1.48, 1.89, "Node", ha="center", va="center", fontsize=6.0, color=DARK)

    box(ax, 0.12, 1.42, 0.62, 0.34, TEAL, "node status\ntable", fs=4.8)
    box(ax, 0.92, 1.55, 0.66, 0.24, BROWN, "consensus", fs=4.8)
    box(ax, 1.78, 1.55, 0.74, 0.24, BROWN, "homogeneity test", fs=4.2)

    ax.add_patch(FancyBboxPatch((0.90, 0.97), 1.74, 0.50, boxstyle="round,pad=0.01,rounding_size=0.06",
                                facecolor=BROWN, edgecolor="none"))
    ax.text(1.77, 1.38, "RS engine", ha="center", va="center", fontsize=4.8, color="white")
    box(ax, 0.98, 1.03, 0.74, 0.25, LIGHT, "encoder", tc=NAVY, fs=4.4, rounding=0.05)
    box(ax, 1.82, 1.03, 0.74, 0.25, LIGHT, "decoder", tc=NAVY, fs=4.4, rounding=0.05)

    box(ax, 0.12, 0.98, 0.62, 0.34, TEAL, "Galois\nfield", fs=4.8)

    arrow(ax, (0.90, 1.59), (0.76, 1.59), style="<|-|>", lw=0.5, ms=3)
    arrow(ax, (1.25, 1.54), (1.25, 1.49), lw=0.5, ms=3)
    arrow(ax, (1.88, 1.54), (1.88, 1.49), lw=0.5, ms=3)
    arrow(ax, (0.74, 1.15), (0.88, 1.15), lw=0.5, ms=3)

    ax.add_patch(Rectangle((0.02, 0.04), 2.92, 0.78, facecolor="none", edgecolor=DARK,
                           linewidth=0.6, linestyle=(0, (3, 2))))
    ax.text(0.05, 0.885, "Ledger", ha="left", va="center", fontsize=5.2, color=DARK)
    arrow(ax, (1.77, 0.945), (1.77, 0.835), style="<|-|>", lw=0.6, ms=3.6)

    bw = 0.84
    for i, lab in enumerate((r"$h$", r"$h{+}1$", r"$h{+}2$")):
        x = 0.09 + i * 0.955
        ax.add_patch(Rectangle((x, 0.08), bw, 0.72, facecolor="none", edgecolor="#BFBFBF",
                               linewidth=0.5, linestyle=(0, (2, 2))))
        ax.text(x + bw / 2, 0.71, rf"block {lab}".replace("$", "$"), ha="center", va="center",
                fontsize=4.6, color=DARK)
        cell(ax, x + 0.04, 0.53, bw - 0.08, 0.13, NAVY, text="block header", fs=4.2, weight="bold")
        cell(ax, x + 0.04, 0.35, bw - 0.08, 0.13, YELLOW, text="shard 1", tc="#3B1A00", fs=4.4)
        ax.text(x + bw / 2, 0.29, r"$\vdots$", ha="center", va="center", fontsize=4.4, color=GREY)
        cell(ax, x + 0.04, 0.13, bw - 0.08, 0.13, YELLOW, text=r"shard $n_0$", tc="#3B1A00", fs=4.4)

    ax.text(1.905, 0.44, r"$\cdots$", ha="center", va="center", fontsize=6, color=GREY)

    fig.savefig(OUT / "Fig1.pdf")
    fig.savefig(OUT / "Fig1.png", dpi=500)
    plt.close(fig)


if __name__ == "__main__":
    fig3()
    fig1()
    print("schematics written")
