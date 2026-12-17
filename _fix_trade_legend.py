import pathlib

p = pathlib.Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\code\make_revision_figures.py")
s = p.read_text(encoding="utf-8")

old = '''    ax.legend([h1, h2], [h1.get_label(), h2.get_label()], loc="upper right",
              fontsize=6.5, handlelength=1.7, borderaxespad=0.25, labelspacing=0.3)
    ax.text(0.06, 0.9, "(a)", transform=ax.transAxes, fontsize=8, color=GREY)'''
new = '''    ax.legend([h1, h2], [h1.get_label(), h2.get_label()], loc="upper center", ncol=2,
              fontsize=6.2, handlelength=1.5, columnspacing=1.4,
              bbox_to_anchor=(0.46, 1.0), borderaxespad=0.2)
    ax.text(0.87, 0.06, "(a)", transform=ax.transAxes, fontsize=8, color=GREY)'''
assert old in s
s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
print("ok")
