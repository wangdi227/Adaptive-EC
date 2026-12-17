"""Dump every bitmap placement in Fig2.pdf / Fig4.pdf as (x, y_top, w, h) boxes."""
import re, zlib
from pathlib import Path
import json

PDF = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper\work")
OUT = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\code")


def streams(data):
    res = {}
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
        res[int(m.group(1))] = raw
    return res


def boxes(pdf_name):
    data = (PDF / pdf_name).read_bytes()
    mb = re.search(rb"/MediaBox\s*\[([^\]]*)\]", data)
    W, H = [float(v) for v in mb.group(1).split()][2:] if mb else (0, 0)
    objs = streams(data)
    content = max((v for v in objs.values() if b" cm" in v), key=len)
    toks = content.split()
    nums, out = [], []
    for i, t in enumerate(toks):
        if t == b"cm" and len(nums) >= 6:
            a, b, c, d, e, f = [float(x) for x in nums[-6:]]
            if abs(a) > 20 and abs(d) > 20:
                out.append((e, f, abs(a), abs(d)))
            nums = []
        elif re.fullmatch(rb"-?\d+(\.\d+)?", t):
            nums.append(t.decode())
        else:
            nums = []
    print(pdf_name, "MediaBox", W, H, "boxes", len(out),
          "x range", round(min(b[0] for b in out), 1), round(max(b[0] + b[2] for b in out), 1),
          "y range", round(min(b[1] for b in out), 1), round(max(b[1] + b[3] for b in out), 1))
    return out


res = {}
for n in ("Fig2.pdf", "Fig4.pdf"):
    res[n] = boxes(n)
    with open(OUT / (n.replace(".pdf", "") + "_boxes.json"), "w") as f:
        json.dump({"boxes": res[n]}, f)
