import sys
from pathlib import Path

p = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper\overleaf_ready\cas-dc-sample.tex")
keys = ("\\section", "\\subsection", "\\paragraph", "\\begin{table", "\\begin{figure", "\\label{tab", "\\label{sec")
for i, line in enumerate(p.read_text(encoding="utf-8").split("\n"), 1):
    if line.startswith(keys):
        print(i, line[:120])
