"""Swap table numbers after moving tab:levels from Section 3 into Section 4.3."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\notes")

LETTER = [
    ("Table 5 now reports $\\kappa$, $k_{sec}$ and the\nvalue used",
     "Table 4 now reports $\\kappa$, $k_{sec}$ and the\nvalue used"),
    ("in Table 5 ($k_{sec}$, $\\kappa$ at three sizes",
     "in Table 4 ($k_{sec}$, $\\kappa$ at three sizes"),
    ("Table 4 quantifies the level profile", "Table 5 quantifies the level profile"),
]

NOTES = [
    ("表 5 = k 表（5 个 n × 3 个块大小）；表 4 = 分层剖面",
     "表 4 = k 表（5 个 n × 3 个块大小）；表 5 = 分层剖面（两者的实测内容都在第 4 节）"),
    ("（表 5、图 6a）", "（表 4、图 6a）"),
    ("表 4 给出量化依据", "表 5 给出量化依据"),
    ("表 4：ℓ=2", "表 5：ℓ=2"),
    ("表 4 到 ℓ=4", "表 5 到 ℓ=4"),
]

for path, pairs in ((ROOT / "response_to_reviewer.md", LETTER), (ROOT / "修订说明_中文.md", NOTES)):
    text = path.read_text(encoding="utf-8")
    before = text
    for old, new in pairs:
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    print(path.name, "changed" if text != before else "unchanged")

# report leftovers
for path in (ROOT / "response_to_reviewer.md", ROOT / "修订说明_中文.md"):
    text = path.read_text(encoding="utf-8")
    for token in ("Table 4", "Table 5", "表 4", "表 5"):
        hits = [i for i in range(len(text)) if text.startswith(token, i)]
        if hits:
            print(path.name, token, len(hits))
