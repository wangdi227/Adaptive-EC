"""Extract embedded bitmaps from Fig2.pdf / Fig4.pdf and locate coloured boxes."""
import re, zlib, sys
from pathlib import Path
import numpy as np
from PIL import Image

PDF = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper\work")
OUT = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper\fig_redraw\src")


def streams(data):
    out = []
    for m in re.finditer(rb"<<(.*?)>>\s*stream\r?\n", data, re.S):
        d = m.group(1)
        start = m.end()
        end = data.find(b"endstream", start)
        if end < 0:
            continue
        raw = data[start:end]
        if b"FlateDecode" in d:
            try:
                raw = zlib.decompress(raw)
            except Exception:
                continue
        w = re.search(rb"/Width\s+(\d+)", d)
        h = re.search(rb"/Height\s+(\d+)", d)
        cs = re.search(rb"/ColorSpace\s*/\w+", d)
        bpc = re.search(rb"/BitsPerComponent\s+(\d+)", d)
        if not (w and h):
            continue
        out.append((int(w.group(1)), int(h.group(1)),
                    int(bpc.group(1)) if bpc else 8,
                    cs.group(0).decode() if cs else "", raw))
    return out


for name in ("Fig2.pdf", "Fig4.pdf"):
    data = (PDF / name).read_bytes()
    ss = streams(data)
    big = sorted(ss, key=lambda t: t[0] * t[1], reverse=True)[:6]
    print(name, "streams", len(ss))
    for i, (w, h, bpc, cs, raw) in enumerate(big):
        print(" ", i, w, h, bpc, cs, len(raw), "expect", w * h * 3)
        if w * h * 3 == len(raw) and bpc == 8:
            Image.fromarray(np.frombuffer(raw, np.uint8).reshape(h, w, 3)).save(
                OUT.parent / f"{name.split('.')[0]}_img{i}.png")
