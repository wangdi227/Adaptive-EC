"""Recover exact placement of every embedded bitmap inside Fig2.pdf / Fig4.pdf.

The pages are a mosaic of small bitmaps (one per coloured box, each with its own
soft shadow).  Each bitmap is drawn through `q a b c d e f cm /ImN Do Q`, so the
`cm` matrix gives us the box origin and size in page units.  Combined with the
median colour of the bitmap we can identify every element without guessing.
"""
import re, zlib, sys
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image

PDF = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper\work")


def decompress_streams(data):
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


def analyse(pdf_name):
    data = (PDF / pdf_name).read_bytes()
    objs = decompress_streams(data)
    # content stream = the object that is not an image and contains "Do"
    content = max((v for k, v in objs.items() if b" Do" in v and b"stream" not in v[:0]),
                  key=len)
    print(pdf_name, "content bytes", len(content))
    toks = content.split()
    placements = []
    imgs = {}
    i = 0
    nums = []
    while i < len(toks):
        t = toks[i]
        if t == b"cm" and len(nums) >= 6:
            placements.append([float(x) for x in nums[-6:]])
            nums = []
        elif re.fullmatch(rb"-?\d+(\.\d+)?", t):
            nums.append(t.decode())
        elif t.startswith(b"/Im") and i + 1 < len(toks) and toks[i + 1] == b"Do":
            imgs.setdefault(t.decode(), 0)
            imgs[t.decode()] += 1
            nums = []
        else:
            nums = []
        i += 1
    print(" cm matrices", len(placements), " images used", sum(imgs.values()))
    mats = [p for p in placements if abs(p[0]) > 1 and abs(p[3]) > 1]
    print(" box-like matrices", len(mats))
    for m in mats[:8]:
        print("   ", [round(x, 1) for x in m])
    return mats, content


for n in ("Fig2.pdf", "Fig4.pdf"):
    analyse(n)
