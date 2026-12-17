import re, zlib, collections, sys
from pathlib import Path
for name in ["Fig2.pdf","Fig4.pdf"]:
    p = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper\work")/name
    data = p.read_bytes()
    cols = collections.Counter()
    for m in re.finditer(rb"stream\r?\n", data):
        start = m.end()
        end = data.find(b"endstream", start)
        if end < 0: continue
        raw = data[start:end]
        try:
            s = zlib.decompress(raw)
        except Exception:
            continue
        txt = s.decode("latin-1", "ignore")
        for mm in re.finditer(r"([0-9.]+) ([0-9.]+) ([0-9.]+) (rg|RG)", txt):
            cols[(mm.group(4), round(float(mm.group(1)),3), round(float(mm.group(2)),3), round(float(mm.group(3)),3))] += 1
    print(name, "streams colors:", len(cols))
    for k,v in cols.most_common(12):
        hexv = "#%02X%02X%02X" % tuple(min(255,int(round(c*255))) for c in k[1:])
        print("   ", k, hexv, v)
