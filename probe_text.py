"""Peek at the text operators/colour of Fig4.pdf around the 'Decode layer by layer' label."""
import re, zlib
from pathlib import Path

PDF = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper\work")
data = (PDF / "Fig4.pdf").read_bytes()
best = b""
for m in re.finditer(rb"(\d+)\s+0\s+obj(.*?)endobj", data, re.S):
    body = m.group(2)
    sm = re.search(rb"stream\r?\n", body)
    if not sm:
        continue
    raw = body[sm.end():body.rfind(b"endstream")]
    if b"FlateDecode" in body[: sm.start()]:
        try:
            raw = zlib.decompress(raw)
        except Exception:
            continue
    if b"Decode" in raw and len(raw) > len(best):
        best = raw
print(len(best))
i = best.find(b"Decode")
print(repr(best[max(0, i - 700):i + 120]))
