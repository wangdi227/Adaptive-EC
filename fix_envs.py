"""Replace theorem-like environments by run-in paragraphs (cas-dc declares none)."""

from __future__ import annotations

from pathlib import Path

PAPER = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper")

PAIRS = [
    (
        "\\begin{proposition}\n\\label{prop:regime}\n",
        "\\paragraph{Proposition 1.}\n",
    ),
    ("\\end{proposition}", ""),
    (
        "\\begin{lemma}[MDS property]\n\\label{lem:mds}\n",
        "\\paragraph{Lemma 1 (MDS property).}\n",
    ),
    ("\\end{lemma}", ""),
    (
        "\\begin{corollary}[Decoding threshold and reserve]\n\\label{cor:slack}\n",
        "\\paragraph{Corollary 1 (decoding threshold and reserve).}\n",
    ),
    ("\\end{corollary}", ""),
    ("\\begin{definition}[Encoding group]\n", "\\paragraph{Definition 1 (encoding group).}\n"),
    ("\\end{definition}", ""),
    ("Proposition~\\ref{prop:regime}", "Proposition 1"),
    ("Lemma~\\ref{lem:mds}", "Lemma 1"),
    ("Corollary~\\ref{cor:slack}", "Corollary 1"),
]

for name in ("cas-dc-sample_revised.tex", "section3_revised.tex", "section4_revised.tex"):
    path = PAPER / name
    text = path.read_text(encoding="utf-8")
    before = text
    for old, new in PAIRS:
        text = text.replace(old, new)
    if text != before:
        path.write_text(text, encoding="utf-8")
    print(name, "changed" if text != before else "unchanged")
