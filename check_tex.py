"""Light-weight sanity checks on the spliced manuscript (no LaTeX available)."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

PAPER = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper")
TEX = (PAPER / "cas-dc-sample_revised.tex").read_text(encoding="utf-8")
BIB = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper\cas-refs.bib").read_text(
    encoding="utf-8", errors="ignore"
)

begins = Counter(re.findall(r"\\begin\{([^}]+)\}", TEX))
ends = Counter(re.findall(r"\\end\{([^}]+)\}", TEX))
for env in sorted(set(begins) | set(ends)):
    if begins[env] != ends[env]:
        print(f"UNBALANCED {env}: begin={begins[env]} end={ends[env]}")

labels = set(re.findall(r"\\label\{([^}]+)\}", TEX))
refs = set(re.findall(r"\\ref\{([^}]+)\}", TEX))
print("undefined refs:", sorted(refs - labels))
print("unreferenced labels:", sorted(labels - refs))

keys = set()
for group in re.findall(r"\\cite\{([^}]+)\}", TEX):
    keys.update(k.strip() for k in group.split(","))
bibkeys = set(re.findall(r"@\w+\{([^,]+),", BIB))
print("missing bib keys:", sorted(keys - bibkeys))

print("brace balance:", TEX.count("{") - TEX.count("}"))
print("$ count (should be even):", TEX.count("$") % 2)
print("figures referenced:", sorted(f for f in set(re.findall(r"includegraphics\[[^\]]*\]\{([^}]+)\}", TEX))))
