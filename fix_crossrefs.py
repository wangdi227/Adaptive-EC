"""Update cross-reference numbers in the response letter and the Chinese notes
to the numbering of the compiled manuscript (subsection-level structure)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\notes")

PAIRS = [
    ("Table 2 now reports", "Table 5 now reports"),
    ("Table 2 reports", "Table 5 reports"),
    ("Table 2/Fig. 6", "Table 5/Fig. 6"),
    ("Table 3 quantifies", "Table 4 quantifies"),
    ("Table 3 and Fig. 6", "Table 4 and Fig. 6"),
    ("Table 3 shows the profile", "Table 4 shows the profile"),
    ("in Table 2 (", "in Table 5 ("),
    ("Table 2 ($k_{sec}$", "Table 5 ($k_{sec}$"),
    ("the new §3.3.2", "the new §3.4"),
    ("the submission's §3.3.2", "§3.4"),
    ("in the new §3.3.3", "in the new §3.5"),
    ("§3.3.1 (programme", "§3.2 (programme"),
    ("表 2 = k 表（5 个 n × 3 个块大小）；表 3 = 分层剖面",
     "表 5 = k 表（5 个 n × 3 个块大小）；表 4 = 分层剖面"),
    ("（表 2、图 6a）", "（表 5、图 6a）"),
    ("表 3 给出量化依据", "表 4 给出量化依据"),
    ("表 3：ℓ=2", "表 4：ℓ=2"),
    ("表 3 到 ℓ=4", "表 4 到 ℓ=4"),
    ("见 §3.3.2 正文", "见 §3.4 正文"),
    ("（见 §3.3.2", "（见 §3.4"),
    ("§3.3.2（引入动态 k", "§3.4（引入动态 k"),
]

for name in ("response_to_reviewer.md", "修订说明_中文.md"):
    path = ROOT / name
    text = path.read_text(encoding="utf-8")
    before = text
    for old, new in PAIRS:
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")
    print(name, "changed" if text != before else "unchanged")
