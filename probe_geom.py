import re, zlib, collections
from pathlib import Path
base = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper\work")
for name in ["Fig2.pdf","Fig4.pdf"]:
    data = (base/name).read_bytes()
    cols=collections.Counter(); rects=[]
    for m in re.finditer(rb"stream\r?\n", data):
        start=m.end(); end=data.find(b"endstream",start)
        if end<0: continue
        try: s=zlib.decompress(data[start:end]).decode("latin-1","ignore")
        except Exception: continue
        for mm in re.finditer(r"([0-9.]+) ([0-9.]+) ([0-9.]+) (rg|RG)", s):
            cols[(mm.group(4),tuple(round(float(x),3) for x in mm.groups()[:3]))]+=1
        for mm in re.finditer(r"([-0-9.]+) ([-0-9.]+) ([-0-9.]+) ([-0-9.]+) re", s):
            w=float(mm.group(3)); h=float(mm.group(4))
            if w>3 and h>3:
                rects.append((round(float(mm.group(1)),1),round(float(mm.group(2)),1),round(w,1),round(h,1)))
    print("==",name)
    for k,v in cols.most_common(40):
        if k[0]=="rg":
            rgb=k[1]; print("  fill #%02X%02X%02X"%tuple(min(255,int(round(c*255))) for c in rgb), v)
    print("  rects:", len(rects))
    for r in sorted(set(rects)):
        print("   ", r)
