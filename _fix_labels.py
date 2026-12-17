import pathlib

p = pathlib.Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\code\make_revision_figures.py")
s = p.read_text(encoding="utf-8")
a_old = 'ax.text(0.04, 0.9, "(a)", transform=ax.transAxes'
a_new = 'ax.text(0.5, 0.93, "(a)", transform=ax.transAxes'
b_old = 'ax.text(0.55, 0.9, "(b)", transform=ax.transAxes'
b_new = 'ax.text(0.04, 0.93, "(b)", transform=ax.transAxes'
print(a_old in s, b_old in s)
s = s.replace(a_old, a_new).replace(b_old, b_new)
p.write_text(s, encoding="utf-8")
