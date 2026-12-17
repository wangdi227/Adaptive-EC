import pathlib

p = pathlib.Path("make_revision_figures.py")
s = p.read_text(encoding="utf-8")
s = s.replace(
    '    ax.text(0.03, 0.06, "(a) bandwidth of the collection round", transform=ax.transAxes, fontsize=6.4, color=GREY)',
    '    ax.text(0.03, 0.92, "(a)", transform=ax.transAxes, fontsize=6.6, color=GREY)',
)
s = s.replace(
    '    ax.text(0.03, 0.06, "(b) latency of the collection round", transform=ax.transAxes, fontsize=6.4, color=GREY)',
    '    ax.text(0.03, 0.92, "(b)", transform=ax.transAxes, fontsize=6.6, color=GREY)\n'
    '    from matplotlib.ticker import NullFormatter, NullLocator\n'
    '    ax.xaxis.set_minor_locator(NullLocator())\n'
    '    ax.xaxis.set_minor_formatter(NullFormatter())',
)
s = s.replace('    ax.legend(loc="upper right", handlelength=1.8)', '    ax.legend(loc="upper right", fontsize=5.8, handlelength=1.6)')
s = s.replace('    ax.legend(loc="lower right", handlelength=1.8)', '    ax.legend(loc="upper left", fontsize=5.8, handlelength=1.6)')
p.write_text(s, encoding="utf-8")
print("patched")
