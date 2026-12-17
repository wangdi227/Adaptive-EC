"""Splice the revised Sections 3 and 4 into a copy of the manuscript."""

from __future__ import annotations

from pathlib import Path

SRC = Path(r"C:\Users\65091\Desktop\BlockChain\_work\overleaf2\cas-dc-sample.tex")
OUT = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper")
S3 = (OUT / "section3_revised.tex").read_text(encoding="utf-8")
S4 = (OUT / "section4_revised.tex").read_text(encoding="utf-8")

lines = SRC.read_text(encoding="utf-8").splitlines(keepends=True)

# locate the block that runs from \section{Adaptive-EC} up to (but excluding) \section{Conclusion}
start = next(i for i, l in enumerate(lines) if l.startswith(r"\section{Adaptive-EC}"))
end = next(i for i, l in enumerate(lines) if l.startswith(r"\section{Conclusion}"))

head = "".join(lines[:start])
tail = "".join(lines[end:])
body = S3.rstrip() + "\n\n" + S4.rstrip() + "\n\n"

# add the packages the revised text needs
head = head.replace(
    r"\usepackage[numbers]{natbib}",
    r"\usepackage[numbers]{natbib}" + "\n" + r"\usepackage{amsmath}" + "\n"
    + r"\usepackage{amssymb}" + "\n" + r"\usepackage{booktabs}",
    1,
)

(OUT / "cas-dc-sample_revised.tex").write_text(head + body + tail, encoding="utf-8")
print("written", (OUT / "cas-dc-sample_revised.tex"))
print("sections replaced: lines", start + 1, "to", end)
