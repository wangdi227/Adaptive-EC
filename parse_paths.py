import re, zlib
from pathlib import Path
base = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision\paper\work")

def streams(data):
    for m in re.finditer(rb"stream\r?\n", data):
        s=m.end(); e=data.find(b"endstream", s)
        if e<0: continue
        try: yield zlib.decompress(data[s:e]).decode("latin-1","ignore")
        except Exception: pass

def mul(M, m):
    a,b,c,d,e,f = m; A,B,C,D,E,F = M
    return (A*a+C*b, B*a+D*b, A*c+C*d, B*c+D*d, A*e+C*f+E, B*e+D*f+F)

def apply(M,x,y):
    A,B,C,D,E,F=M; return (A*x+C*y+E, B*x+D*y+F)

tokre = re.compile(r"[^\s]+")
path_ops = set("mlc")
paint = set(["f","F","f*","S","s","B","B*","b"])
for name in ["Fig2.pdf","Fig4.pdf"]:
    data=(base/name).read_bytes()
    out=[]
    for s in streams(data):
        toks=tokre.findall(s)
        M=(1,0,0,1,0,0); stack=[]
        pts=[]; fill=None; num=[]
        i=0
        while i<len(toks):
            t=toks[i]
            if re.fullmatch(r"-?(\d+\.?\d*|\.\d+)", t):
                num.append(float(t)); i+=1; continue
            if t=="rg" and len(num)>=3:
                fill=tuple(round(v,3) for v in num[-3:])
            elif t=="rg" or t=="RG":
                pass
            elif t=="cm" and len(num)>=6:
                M=mul(M, tuple(num[-6:]))
            elif t=="q":
                stack.append(M)
            elif t=="Q":
                M=stack.pop() if stack else (1,0,0,1,0,0)
            elif t in path_ops:
                n=len(num)
                if t=="m" and n>=2: pts.append(apply(M,num[-2],num[-1]))
                elif t=="l" and n>=2: pts.append(apply(M,num[-2],num[-1]))
                elif t=="c" and n>=6:
                    pts.append(apply(M,num[-6],num[-5])); pts.append(apply(M,num[-2],num[-1]))
            elif t in paint:
                if pts and fill and fill!=(0.0,0.0,0.0):
                    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
                    w=max(xs)-min(xs); h=max(ys)-min(ys)
                    out.append((round(min(xs),1),round(min(ys),1),round(w,1),round(h,1),fill,t))
                pts=[]
            num=[] if t not in ("v","y") else num
            i+=1
    print("==",name,len(out))
    # merge big fills only
    for o in sorted(out, key=lambda r:(-r[2]*r[3])):
        w,h=o[2],o[3]
        if w*h>2000:
            print("  x=%6.1f y=%6.1f w=%6.1f h=%6.1f  #%02X%02X%02X  %s"%(o[0],o[1],w,h,*(min(255,int(round(c*255))) for c in o[4]),o[5]))

