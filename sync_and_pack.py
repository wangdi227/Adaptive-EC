"""Sync copies, refresh section excerpts, rebuild the Overleaf and code packages."""

from __future__ import annotations

import hashlib
import shutil
import zipfile
from pathlib import Path

ROOT = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision")
SRC = ROOT / "paper" / "overleaf_ready"
CODE = ROOT / "code"
PKG = ROOT / "Adaptive-EC-code"
tex = (SRC / "cas-dc-sample.tex").read_text(encoding="utf-8")

# ---- copies of the manuscript
(ROOT / "paper" / "cas-dc-sample_revised.tex").write_text(tex, encoding="utf-8")
shutil.copy2(SRC / "cas-dc-sample.pdf", ROOT / "paper" / "Adaptive-EC-revised.pdf")


def excerpt(start_marker: str, end_marker: str) -> str:
    a = tex.index(start_marker)
    b = tex.index(end_marker)
    return tex[a:b]


(ROOT / "paper" / "section3_revised.tex").write_text(
    excerpt("\\section{Adaptive-EC}", "\\section{Experiments and Discussion}"), encoding="utf-8"
)
(ROOT / "paper" / "section4_revised.tex").write_text(
    excerpt("\\section{Experiments and Discussion}", "\\section{Conclusion}"), encoding="utf-8"
)

# ---- Overleaf package
out = ROOT / "Adaptive-EC-revised-overleaf.zip"

# allow-list: only the files the manuscript needs, so probe/marked/trial
# artefacts left in the working directory never leak into the submission zip
KEEP_SUFFIX = {".cls", ".sty", ".bst", ".bib"}
KEEP_NAMES = {"cas-dc-sample.tex", "Graphical abstract.pdf", "wang.png", "ma.png", "lei.png", "cao.png"}
n = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(SRC.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        rel = p.relative_to(SRC).as_posix()
        keep = (
            p.suffix in KEEP_SUFFIX
            or p.name in KEEP_NAMES
            or (p.name.startswith("Fig") and p.suffix == ".pdf")
            or rel.startswith("thumbnails/")
        )
        if not keep:
            continue
        z.write(p, rel)
        n += 1
print("overleaf zip files:", n, "size:", out.stat().st_size)
print("pdf size:", (ROOT / "paper" / "Adaptive-EC-revised.pdf").stat().st_size)

# ---- code package: sync scripts, results, figures
scripts = [
    "model.py", "make_figures.py", "make_revision_figures.py",
    "run_revision_experiments.py", "run_scaling_experiments.py",
    "run_experiments.py", "run_endpoint_experiments.py", "run_endpoint_kdynamic.py",
    "k_table.py", "check_numbers.py", "codec.py", "gf256.py",
    "local_cluster.py", "microbench.py", "run_all.py",
]
for name in scripts:
    src = CODE / name
    if src.exists():
        shutil.copy2(src, PKG / name)

fig = PKG / "make_revision_figures.py"
s = fig.read_text(encoding="utf-8")
s = s.replace(
    'OUT = Path(__file__).resolve().parent.parent / "figures_revision"',
    'OUT = Path(__file__).resolve().parent / "figures"',
)
fig.write_text(s, encoding="utf-8")

for f in (CODE / "results").glob("*.csv"):
    shutil.copy2(f, PKG / "results" / f.name)
for name in ("k_table.json", "calibration.json", "sha256_benchmark.json"):
    src = CODE / "results" / name
    if src.exists():
        shutil.copy2(src, PKG / "results" / name)



# ---- manifest
files = sorted(p for p in PKG.rglob("*") if p.is_file() and p.name != "MANIFEST.sha256")
lines = []
for p in files:
    lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(PKG).as_posix()}")
(PKG / "MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

code_zip = ROOT / "Adaptive-EC-code.zip"
with zipfile.ZipFile(code_zip, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(PKG.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            z.write(p, f"Adaptive-EC-code/{p.relative_to(PKG).as_posix()}")
print("code files:", len(files), "code zip:", code_zip.stat().st_size)
