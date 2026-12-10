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
    W, H = 3.30, 2.42
    with plt.rc_context({"font.family": "sans-serif",
                         "font.sans-serif": ["DejaVu Sans"],
                         "mathtext.fontset": "dejavusans"}):
        fig = plt.figure(figsize=(W, H))
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(0, W)
        ax.set_ylim(0, H)
        ax.axis("off")
        dark = "#1F3864"
        NAVY, TEAL, ORANGE = "#2E4374", "#12897F", "#E8730F"

        def comp(x, y, w, h, fc, head, lines):
            ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.03",
                                        facecolor=fc, edgecolor="white", linewidth=0.9, zorder=2))
            ax.text(x + w / 2, y + h - 0.14, head, ha="center", va="center", color="white",
                    fontsize=7.6, fontweight="bold", zorder=3)
            ax.text(x + w / 2, y + h - 0.28, "\n".join(lines), ha="center", va="top",
                    color="white", fontsize=6.8, zorder=3, linespacing=1.35)

        # ---------------- node
        ax.add_patch(FancyBboxPatch((0.02, 1.02), 3.26, 1.38,
                                    boxstyle="round,pad=0.004,rounding_size=0.05",
                                    facecolor="white", edgecolor="#808080", linewidth=0.8))
        ax.text(0.10, 2.30, "node", ha="left", va="center", fontsize=7.6, fontweight="bold",
                color=dark)

        comp(0.10, 1.68, 1.52, 0.54, NAVY, "consensus", ["certified header,", "epoch $e$"])
        comp(1.68, 1.68, 1.52, 0.54, NAVY, "descriptor", ["per group:", "$N_g$, $k_g$, $n_g$"])
        comp(0.10, 1.08, 1.52, 0.54, TEAL, "RS engine", ["encode / decode,", "$G(n_g,k_g)$"])
        comp(1.68, 1.08, 1.52, 0.54, ORANGE, "verification", ["fingerprint first,", "block hash after"])

        # ---------------- between the two panels
        arrow(ax, (1.02, 1.00), (1.02, 0.82), lw=1.2, ms=7.0, colour="#3C5A99")
        ax.text(0.96, 0.91, "write", ha="right", va="center", fontsize=6.6, color="#3C5A99")
        arrow(ax, (2.26, 0.82), (2.26, 1.00), lw=1.2, ms=7.0, colour="#5FA83B")
        ax.text(2.32, 0.91, "read", ha="left", va="center", fontsize=6.6, color="#4E8A31")

        # ---------------- ledger
        ax.add_patch(Rectangle((0.02, 0.02), 3.26, 0.76, facecolor="none", edgecolor="#808080",
                               linewidth=0.8, linestyle=(0, (3, 2))))
        ax.text(0.10, 0.66, "ledger", ha="left", va="center", fontsize=7.6, fontweight="bold",
                color=dark)
        for i, lab in enumerate(("h", "h{+}1", "h{+}2")):
            x = 0.14 + i * 0.76
            cell(ax, x, 0.32, 0.70, 0.26, NAVY, ec="white", lw=0.9,
                 text=rf"block ${lab}$", fs=6.8, weight="bold")
            if i < 2:
                arrow(ax, (x + 0.71, 0.45), (x + 0.75, 0.45), lw=1.0, ms=5.4, colour="#3C5A99")
            for c in range(4):
                cell(ax, x + 0.03 + c * 0.17, 0.09, 0.13, 0.17, TEAL, ec="white", lw=0.7)
        ax.text(2.46, 0.42, "header +\none shard\nper node", ha="left", va="center", fontsize=6.2,
                color="#404040", linespacing=1.35)

        fig.savefig(OUT / "Fig1.pdf")
        fig.savefig(OUT / "Fig1.png", dpi=600)
        plt.close(fig)


if __name__ == "__main__":
    fig3()
    fig1()
    print("schematics written")
