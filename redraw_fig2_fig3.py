"""Redraw Fig. 2 and Fig. 3 (paper numbering) as clean vector figures.

Fig. 2 -> original file Fig2.pdf : change of the shard tree on node exit and node join.
Fig. 3 -> original file Fig4.pdf : decoding path through the shard tree.

Geometry follows the boxes recovered from the original drawings (the originals are
mosaics of bitmaps, so the placement matrices inside the PDF give every box position),
so the layout and proportions follow the published figures. Every element is a vector
object; nothing is traced or embedded as a bitmap.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "paper" / "fig_redraw"
OUT.mkdir(exist_ok=True)

TEAL = "#008D91"
ORANGE = "#ED7D31"
NAVY = "#1E4E79"
BLUE = "#41719C"
GREEN = "#70AD47"
BROWN = "#833C0B"
PURPLE = "#7030A0"
DASH = "#A6A6A6"
SHADOW = "#E4E8EB"
WHITE = "#FFFFFF"

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["DejaVu Serif"],
        "pdf.fonttype": 42,
        "svg.fonttype": "path",
    }
)


def box(ax, x, y, w, h, fc, shadow=True, z=3):
    if shadow:
        ax.add_patch(Rectangle((x + 1.4, y + 1.7), w, h, facecolor=SHADOW,
                               edgecolor="none", zorder=z - 1))
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor="none", zorder=z))


def arrow(ax, x1, y1, x2, y2, color, lw=1.2, scale=7, z=4):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                 mutation_scale=scale, linewidth=lw, color=color,
                                 shrinkA=0, shrinkB=0, zorder=z, joinstyle="miter"))


def tunnel(ax, x, y, w, h, fc, label, fs=9.0, leftward=False, z=6):
    """Thick horizontal arrow with a tapered head and a white bold label."""
    body = h * 0.46
    head = w * 0.16
    y0 = y + (h - body) / 2
    if not leftward:
        pts = [(x, y0), (x + w - head, y0), (x + w - head, y + h * 0.06),
               (x + w, y + h / 2), (x + w - head, y + h * 0.94),
               (x + w - head, y0 + body), (x, y0 + body)]
    else:
        pts = [(x + w, y0), (x + head, y0), (x + head, y + h * 0.06),
               (x, y + h / 2), (x + head, y + h * 0.94),
               (x + head, y0 + body), (x + w, y0 + body)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=fc, edgecolor="none", zorder=z))
    tx = x + head + (w - head) / 2 if leftward else x + (w - head) / 2
    ax.text(tx, y + h / 2, label, ha="center", va="center",
            color=WHITE, fontsize=fs, fontweight="bold", zorder=z + 1)


def dashed(ax, x, y, w, h, lw=0.8, z=5):
    ax.add_patch(Rectangle((x, y), w, h, fill=False, edgecolor=DASH,
                           linewidth=lw, linestyle=(0, (4, 3)), zorder=z))


def dots(ax, x, y, fs=8):
    ax.text(x, y, "...", ha="center", va="center", fontsize=fs, zorder=5)


def fig2():
    fig, ax = plt.subplots(figsize=(9.0, 3.16))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, 1933)
    ax.set_ylim(678, 0)
    ax.set_aspect("auto")
    ax.axis("off")

    bw, bh = 82, 68
    r1, r2, r3 = 185, 340, 500
    bwb, bhb, by = 195, 88, 25

    def block(cx):
        box(ax, cx - bwb / 2, by, bwb, bhb, NAVY)
        ax.text(cx, by + bhb / 2, "Block", ha="center", va="center",
                color=WHITE, fontsize=10.5, zorder=5)

    s1 = (165, 265, 365, 465, 600)
    s2a = (745, 845, 945, 1045, 1225)
    s2b = (745, 845, 945, 1225)
    s3a = (1390, 1490, 1600, 1700, 1845)
    s3b = (1390, 1490, 1600, 1845)
    s3c = (1430, 1530, 1845)

    # ---- stage 1 -------------------------------------------------------
    block(450)
    for x in s1:
        box(ax, x, r1, bw, bh, TEAL)
        arrow(ax, 450, by + bhb, x + bw / 2, r1, BLUE, lw=1.1, scale=6)
    dots(ax, 577, r1 + bh / 2, fs=7)

    # ---- stage 2 -------------------------------------------------------
    block(1010)
    for x, fc in ((s2a[0], TEAL), (s2a[1], TEAL), (s2a[2], TEAL),
                  (s2a[3], ORANGE), (s2a[4], TEAL)):
        box(ax, x, r1, bw, bh, fc)
        arrow(ax, 1010, by + bhb, x + bw / 2, r1, BLUE, lw=1.1, scale=6)
    dots(ax, 1170, r1 + bh / 2, fs=7)

    for x in s2b:
        box(ax, x, r2, bw, bh, TEAL)
    dots(ax, 1095, r2 + bh / 2, fs=7)
    for tx in s2b:
        arrow(ax, s2a[3] + bw / 2, r1 + bh, tx + bw / 2, r2, BLUE, lw=1.1, scale=6)

    dashed(ax, s2a[2] - 5, r1 - 6, bw + 10, bh + 12)
    dashed(ax, s2b[2] - 5, r2 - 6, bw + 10, bh + 12)

    # ---- stage 3 -------------------------------------------------------
    block(1550)
    for x, fc in ((s3a[0], TEAL), (s3a[1], TEAL), (s3a[2], ORANGE),
                  (s3a[3], ORANGE), (s3a[4], TEAL)):
        box(ax, x, r1, bw, bh, fc)
        arrow(ax, 1550, by + bhb, x + bw / 2, r1, BLUE, lw=1.1, scale=6)
    dots(ax, 1812, r1 + bh / 2, fs=7)

    for x, fc in ((s3b[0], TEAL), (s3b[1], TEAL), (s3b[2], ORANGE), (s3b[3], TEAL)):
        box(ax, x, r2, bw, bh, fc)
    dots(ax, 1725, r2 + bh / 2, fs=7)
    for tx in s3b:
        arrow(ax, s3a[2] + bw, r1 + bh, tx + bw / 2, r2, BLUE, lw=1.1, scale=6)

    for x in s3c:
        box(ax, x, r3, bw, bh, TEAL)
    dots(ax, 1675, r3 + bh / 2, fs=7)
    for tx in s3c:
        arrow(ax, s3b[2] + bw / 2, r2 + bh, tx + bw / 2, r3, BLUE, lw=1.1, scale=6)

    dashed(ax, s3a[2] - 5, r1 - 6, bw + 10, bh + 12)
    dashed(ax, s3b[2] - 5, r2 - 6, bw + 10, bh + 12)

    # ---- event arrows --------------------------------------------------
    tunnel(ax, 690, 30, 185, 48, BROWN, "node exit", fs=8.5)
    tunnel(ax, 1150, 30, 185, 48, BROWN, "node exit", fs=8.5)
    tunnel(ax, 480, 400, 190, 48, PURPLE, "node join", fs=8.5, leftward=True)
    tunnel(ax, 895, 560, 190, 48, PURPLE, "node join", fs=8.5, leftward=True)

    # ---- decoding paths, stage 2 ---------------------------------------
    bus = 520
    for x in (s2b[0], s2b[1]):
        ax.plot([x + bw / 2, x + bw / 2], [r2 + bh, bus], color=GREEN, lw=1.0, zorder=4)
    ax.plot([s2b[0] + bw / 2, s2b[3] + bw / 2], [bus, bus], color=GREEN, lw=1.0, zorder=4)
    arrow(ax, s1[3] + bw / 2, bus, s1[3] + bw / 2, r1 + bh, GREEN, lw=1.0, scale=6)
    ax.plot([s2b[2] + bw / 2, s2b[2] + bw / 2], [r2 + bh + 2, bus], color=GREEN, lw=1.0, zorder=4)
    arrow(ax, s2b[2] + bw / 2, bus, s2b[2] + bw / 2, r2 + bh, GREEN, lw=1.0, scale=6)

    # ---- decoding paths, stage 3 ---------------------------------------
    bus3 = 630
    ax.plot([s3c[2] + bw / 2, s3c[2] + bw / 2], [r3 + bh, bus3], color=GREEN, lw=1.0, zorder=4)
    ax.plot([s3b[0] + bw / 2, s3c[2] + bw / 2], [bus3, bus3], color=GREEN, lw=1.0, zorder=4)
    for x in (s3b[0], s3b[1]):
        ax.plot([x + bw / 2, x + bw / 2], [r2 + bh, bus3], color=GREEN, lw=1.0, zorder=4)
    arrow(ax, s3c[2] + bw / 2, bus3, s3c[2] + bw / 2, r3 + bh, GREEN, lw=1.0, scale=6)

    # ---- legend --------------------------------------------------------
    dashed(ax, 4, 405, 420, 262, lw=1.1)
    box(ax, 28, 425, 34, 26, TEAL, shadow=False)
    ax.text(76, 438, "Surviving Data Block", va="center", fontsize=8.5)
    box(ax, 28, 485, 34, 26, ORANGE, shadow=False)
    ax.text(76, 498, "Missing Data Block", va="center", fontsize=8.5)
    arrow(ax, 28, 558, 66, 558, BLUE, lw=1.0, scale=6)
    ax.text(76, 559, "Encoding", va="center", fontsize=8.5)
    arrow(ax, 28, 632, 66, 632, GREEN, lw=1.0, scale=6)
    ax.text(76, 633, "Decoding", va="center", fontsize=8.5)

    fig.savefig(OUT / "Fig2_redraw.pdf", bbox_inches=None)
    fig.savefig(OUT / "Fig2_redraw.png", dpi=200, bbox_inches=None)
    plt.close(fig)


def fig3():
    fig, ax = plt.subplots(figsize=(5.0, 3.8))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, 394)
    ax.set_ylim(300, 0)
    ax.set_aspect("equal")
    ax.axis("off")

    bw, bh = 33, 29
    cols = [66, 106, 141, 183, 253]

    box(ax, 125, 7, 73, 33, NAVY)
    ax.text(161.5, 23.5, "Block", ha="center", va="center", color=WHITE,
            fontsize=9.5, zorder=5)

    l1y, l2y, l3y = 76, 127, 190
    l1 = [(cols[0], TEAL, "ds$_1$"), (cols[1], TEAL, "ds$_2$"), (cols[2], ORANGE, "ds$_3$"),
          (cols[3], ORANGE, "ds$_4$"), (cols[4], TEAL, "ds$_i$")]
    for x, fc, lab in l1:
        box(ax, x, l1y, bw, bh, fc)
        ax.text(x + bw / 2, l1y + bh / 2, lab, ha="center", va="center",
                color="#1F2A36", fontsize=8, zorder=5)
        arrow(ax, 161.5, 40, x + bw / 2, l1y, BLUE, lw=1.2, scale=6)
    dots(ax, 226, l1y + bh / 2)

    for x, fc in ((cols[0], TEAL), (cols[1], TEAL), (cols[2], ORANGE), (cols[4], TEAL)):
        box(ax, x, l2y, bw, bh, fc)
    dots(ax, 226, l2y + bh / 2)
    for tx in (cols[0] + bw / 2, cols[1] + bw / 2, cols[2] + bw / 2, cols[4] + bw / 2):
        arrow(ax, 183, l1y + bh, tx, l2y, BLUE, lw=1.2, scale=6)

    for x, fc in ((cols[0], TEAL), (cols[1], TEAL), (cols[4], TEAL)):
        box(ax, x, l3y, bw, bh, fc)
    dots(ax, 226, l3y + bh / 2)
    for tx in (cols[0] + bw / 2, cols[1] + bw / 2, cols[4] + bw / 2):
        arrow(ax, 157.5, l2y + bh, tx, l3y, BLUE, lw=1.2, scale=6)

    dashed(ax, cols[2] - 3, l1y - 4, bw + 6, l2y + bh - l1y + 4)

    ax.text(6, l1y + bh / 2, "Layer_1", va="center", fontsize=9.5)
    ax.text(6, l2y + bh / 2, "Layer_2", va="center", fontsize=9.5)
    ax.text(6, l3y + bh / 2, "Layer_x", va="center", fontsize=9.5)

    ax.add_patch(Polygon([(294, 30), (322, 30), (308, 14)], closed=True,
                         facecolor=GREEN, edgecolor="white", lw=0.6, zorder=3))
    ax.add_patch(Rectangle((299, 30), 17, 205, facecolor=GREEN,
                           edgecolor="white", lw=0.6, zorder=3))
    ax.text(307.5, 132, "Decode layer by layer", rotation=-90, ha="center", va="center",
            color="#111111", fontsize=9.5, zorder=5)

    fig.savefig(OUT / "Fig3_redraw.pdf", bbox_inches=None)
    fig.savefig(OUT / "Fig3_redraw.png", dpi=200, bbox_inches=None)
    plt.close(fig)


if __name__ == "__main__":
    fig2()
    fig3()
    print("written to", OUT)



