import pathlib
import re

p = pathlib.Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\code\make_revision_figures.py")
s = p.read_text(encoding="utf-8")

# rcParams: match make_figures.py exactly so the three new figures share its type scale
old_rc = '''        "font.size": 7.2,
        "axes.linewidth": 0.6,'''
new_rc = '''        "font.size": 8,
        "axes.labelsize": 8,
        "axes.titlesize": 8,
        "legend.fontsize": 6.5,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "axes.linewidth": 0.6,'''
assert old_rc in s
s = s.replace(old_rc, new_rc)

# figure canvases: full-width, same as the figures of Sections 4.4-4.6
for old, new in (
    ("figsize=(3.4, 2.3)", "figsize=(7.0, 2.5)"),
    ("figsize=(3.5, 2.35)", "figsize=(7.0, 2.5)"),
    ("figsize=(3.35, 2.35)", "figsize=(7.0, 2.5)"),
):
    s = s.replace(old, new)

# type sizes passed explicitly must follow the new scale
for old, new in (
    ("fontsize=5.6, handlelength=1.8", "fontsize=6.5, handlelength=1.8"),
    ("fontsize=5.5, handlelength=1.7", "fontsize=6.5, handlelength=1.7"),
    ("fontsize=6.6, color=GREY", "fontsize=8, color=GREY"),
    ("fontsize=6.3, color=GREY", "fontsize=7.5, color=GREY"),
    ("fontsize=6.4, color=GREY", "fontsize=7.5, color=GREY"),
    ("labelsize=6.0, pad=1.2", "labelsize=7, pad=1.5"),
    ("ms=2.4, lw=1.0", "ms=3.2, lw=1.1"),
    ("ms=2.2, lw=1.1", "ms=3.0, lw=1.1"),
    ("ms=2.0, lw=1.0", "ms=2.8, lw=1.0"),
    ("ms=2.0, lw=1.0, label=\"Depth", "ms=2.8, lw=1.0, label=\"Depth"),
):
    s = s.replace(old, new)

p.write_text(s, encoding="utf-8")
print("rc + sizes patched")
for m in re.finditer(r"figsize=\([^)]*\)", s):
    print(m.group(0))
