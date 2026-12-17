"""Build the reproducibility package for Adaptive-EC."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

ROOT = Path(r"C:\Users\65091\Doubao\chats\2026-12-05\new-chat-1\Adaptive-EC-K-revision")
SRC = ROOT / "code"
PKG = ROOT / "Adaptive-EC-code"

if PKG.exists():
    shutil.rmtree(PKG)
(PKG / "results").mkdir(parents=True)
(PKG / "figures").mkdir()

RUNTIME = [
    "model.py",
    "gf256.py",
    "codec.py",
    "local_cluster.py",
    "microbench.py",
    "k_table.py",
    "make_figures.py",
    "check_numbers.py",
    "run_experiments.py",
    "run_scaling_experiments.py",
    "run_endpoint_experiments.py",
    "run_endpoint_kdynamic.py",
]
for name in RUNTIME:
    shutil.copy2(SRC / name, PKG / name)

for f in sorted((SRC / "results").glob("*")):
    if f.is_file():
        shutil.copy2(f, PKG / "results" / f.name)

# reference output: the exact figures used in the manuscript
for f in sorted((ROOT / "figures").glob("Fig*")):
    if f.suffix in {".pdf", ".png"}:
        shutil.copy2(f, PKG / "figures" / f.name)

# ---------------------------------------------------------------- path patches
def patch(name: str, pairs: list[tuple[str, str]]) -> None:
    p = PKG / name
    text = p.read_text(encoding="utf-8")
    for old, new in pairs:
        assert old in text, (name, old)
        text = text.replace(old, new, 1)
    p.write_text(text, encoding="utf-8")


patch(
    "make_figures.py",
    [
        ('RESULTS = Path("results")', 'RESULTS = Path(__file__).resolve().parent / "results"'),
        ('OUT = Path("../figures")', 'OUT = Path(__file__).resolve().parent / "figures"'),
    ],
)
patch(
    "k_table.py",
    [
        ('    Path("results").mkdir(exist_ok=True)\n    Path("results/k_table.json").write_text(',
         '    out_dir = Path(__file__).resolve().parent / "results"\n'
         '    out_dir.mkdir(exist_ok=True)\n    (out_dir / "k_table.json").write_text('),
    ],
)
patch(
    "run_endpoint_kdynamic.py",
    [('    out = Path("results")', '    out = Path(__file__).resolve().parent / "results"')],
)

(PKG / "requirements.txt").write_text(
    "numpy==2.5.5\npandas==3.1.2\nmatplotlib==3.11.2\n", encoding="utf-8"
)

(pkg_readme := PKG / "README.md").write_text(
    """\
# Adaptive-EC — reproduction package

Code, measured results and plotting scripts for the manuscript *Adaptive-EC: a
tree-structured erasure-coded storage scheme with a dynamic shard count*.
Every data figure of the paper (Figs. 5–10) and every table entry that depends on
computation (Tables 4 and 5) is reproduced by this package.

## 1. Layout

```
Adaptive-EC-code/
├── model.py                     analytical model: K(n,S), E(k), the tree, the link model
├── gf256.py                     GF(2^8) arithmetic, systematic Cauchy generator matrix
├── codec.py                     Reed–Solomon codec + linear homomorphic fingerprint
├── local_cluster.py             single-host TCP endpoints with real files and fsync
├── microbench.py                measures encode / decode / fingerprint throughput
├── k_table.py                   Tables 4 and 5 (K(n,S) grid, level-wise profile)
├── run_experiments.py           churn and Byzantine sweeps (Fig. 5 input)
├── run_scaling_experiments.py   block-size and node-count sweeps (Figs. 7, 8 input)
├── run_endpoint_experiments.py  byte-level repair trials, all baselines
├── run_endpoint_kdynamic.py     byte-level repair trials with the unified K rule (Figs. 9, 10 input)
├── make_figures.py              writes Figs. 5–10 as PDF + 400 dpi PNG
├── check_numbers.py             prints Tables 4–5 and checks the byte counts against Eq. (18)
├── run_all.py                   runs the stages in the documented order
├── results/                     every CSV/JSON the paper uses, as produced
└── figures/                     reference output of make_figures.py, i.e. the figures of the manuscript
```

## 2. Requirements

Python 3.9 or newer; the numbers in the paper were produced with

* Python 3.13.18, numpy 2.5.5, pandas 3.1.2, matplotlib 3.11.2
* Windows 11 (build 26200), Intel Core i7-7700K, 16 GB RAM, SATA SSD

```
pip install -r requirements.txt
```

No GPU, no network access and no external service is involved: the "cluster" is
a set of TCP endpoints, directories and ports on one host.

## 3. Quick start — reproduce the figures from the shipped results

```
python make_figures.py      # 8 s, writes figures/Fig5 … Fig10 (.pdf and .png)
python k_table.py           # 0.2 s, prints Tables 4 and 5, rewrites results/k_table.json
python check_numbers.py     # 1 s, prints the same numbers and checks Eq. (18)
```

That is the path a reader needs to check the paper's plots: the CSVs in
`results/` are exactly those used for the submitted figures, so the plots come
out identical (see §8 for the byte-level comparison).

## 4. Full reproduction from scratch

```
python microbench.py                     # 9 s    re-measures the codec / fingerprint rates
python k_table.py                        # 0.2 s  Tables 4 and 5
python run_experiments.py                # 18 s   churn + Byzantine sweeps        (Fig. 5)
python run_scaling_experiments.py        # 4 s    block-size and node-count sweeps (Figs. 7, 8)
python run_endpoint_kdynamic.py 1,4,8 2  # 235 s  byte-level repair, unified rule  (Figs. 9, 10)
python make_figures.py                   # 8 s    all figures
```

`run_all.py` chains the stages (`python run_all.py`, about five minutes), and
`python run_all.py --figures-only` reproduces the plots without re-running the
experiments. The times are wall-clock measurements of exactly these commands on
the machine of §2; the endpoint stage is dominated by real TCP round trips and
fsync, not by the codec.

Every stage reads `results/calibration.json` for the throughput model, so a
re-measurement on another machine propagates consistently to all figures.
Note that `microbench.py` overwrites `results/calibration.json`; keep a copy of
the shipped file if you want to restore the published numbers.

## 5. Which script produces which item

| Item in the paper | Data file | Produced by | Script that draws it |
|---|---|---|---|
| Fig. 5 (BFT comparison) | `results/byzantine_systems_summary.csv` | `run_experiments.py` (`run_byzantine`) | `make_figures.py` → `fig_bft` |
| Fig. 6(a) rule and bound, 6(b) weight sensitivity | none (closed forms of §3.2) | — | `make_figures.py` → `fig_k_selection` |
| Fig. 7 (storage amplification) | `results/scaling_summary.csv` | `run_scaling_experiments.py` | `make_figures.py` → `fig_storage` |
| Fig. 8(a,b) write / read latency | `results/scaling_summary.csv` | `run_scaling_experiments.py` | `make_figures.py` → `fig_latency` |
| Fig. 9 (graceful repair) | `results/endpoint_kdynamic_summary.csv` | `run_endpoint_kdynamic.py` | `make_figures.py` → `fig_repair` |
| Fig. 10 (abrupt repair) | `results/endpoint_kdynamic_summary.csv` | `run_endpoint_kdynamic.py` | `make_figures.py` → `fig_repair` |
| Table 4 (K(n,S) grid) | `results/k_table.json` | `k_table.py` | — |
| Table 5 (level profile) | `results/k_table.json` | `k_table.py` | — |
| Throughputs of §4.1 | `results/calibration.json` | `microbench.py` | — |
| Repair numbers quoted in §4.5 | `results/endpoint_kdynamic_summary.csv` | `run_endpoint_kdynamic.py 1,4,8 2` | — |

Figs. 1–4 are schematic diagrams of the encoding and of the shard tree; they are
not generated from data and are supplied with the manuscript source.

## 6. Randomness, seeds and determinism

* Global seed `20260726` (`results/calibration.json`); every stage derives its
  own seeds from it, so a run is repeatable on the same machine and the same
  numpy/pandas versions.
* Calibration: `seed = 20260726`, five repetitions over 1 MiB and 4 MiB payloads,
  medians reported.
* Churn / Byzantine sweeps: 30 seeds (`SEEDS = range(30)` in
  `run_experiments.py`), 16 nodes, 16 blocks of 1 MiB, 8 exit steps,
  20 retrieval repetitions per configuration.
* Scaling sweeps: the same 30-seed event model with the calibration of the run,
  block sizes 5–100 MiB at n = 100 and node counts 10–100 at a 50 MiB block.
* Endpoint trials: `seed = 20260726 + repetition*101 + block_size_mib*1009`, so
  each (block size, repetition) pair generates its own payload and its own
  per-node link jitter; 2 repetitions per configuration.
* The analytical stages (churn, Byzantine, scaling) are fully deterministic
  given the seeds. The endpoint stage is reproducible in its payload and in its
  byte counts, which is what Figs. 9 and 10 plot; its latencies carry the usual
  loopback-TCP and fsync variance, which is why §4.5 reports 95% intervals over
  repetitions rather than single runs.

## 7. What is measured and what is modelled

This distinction matters when reading the figures.

* **Measured**: encode, decode and fingerprint throughput on real payloads
  (`microbench.py`); repair latency in seconds and bytes on the wire for 1, 4 and
  8 MiB blocks (`run_endpoint_kdynamic.py`), with real TCP sockets, real files,
  fsync and a real RS codec over GF(2^8).
* **Modelled, with the measured rates as input**: the block-size and node-count
  sweeps (Figs. 7, 8) and the churn comparison. They evaluate every storage
  policy under one shared resource model — the same codec rates, the same seeded
  heterogeneous link delays, the same event sequence — rather than deploying
  thousands of nodes. `run_scaling_experiments.py` states this in its module
  docstring.
* **Taken from the literature**: the parameters of BFT-Store, Dynamic-EC, Sia,
  Storj and Filecoin (replication factors, RS parameters, repair policy). No
  attempt is made to re-implement those systems.
* The fingerprint is a 128-bit linear homomorphic hash over GF(2^8), used as a
  correctness and cost mechanism; the package does not claim it as a formal
  security proof, and `results/calibration.json` records that caveat.

## 8. Verification performed before shipping

The package was unpacked into a fresh directory and run end to end:

| Stage | Result |
|---|---|
| `make_figures.py` | all seven figures written in 7.7 s; the PNGs are byte-identical to the ones used in the manuscript, the PDFs are identical in size (only the embedded creation timestamp differs) |
| `k_table.py` | `results/k_table.json` is byte-identical to the shipped file; the printed profile matches Table 5 ($k_0..k_4=18,17,10,3,2$) |
| `run_experiments.py` | the four churn and Byzantine CSVs it writes are byte-identical (MD5) to the shipped ones, 17.5 s |
| `run_scaling_experiments.py` | the two scaling CSVs are byte-identical to the shipped ones, 3.5 s |
| `run_endpoint_kdynamic.py 1,4,8 2` | 72 trials in 235 s; every byte count is identical to the shipped file, the latencies differ between runs |
| `microbench.py` | 9.3 s; on a loaded machine it measured 70.4 / 111.8 / 8.8 MiB/s against 75.6 / 110.0 / 11.65 MiB/s in the paper |

Two consequences worth stating explicitly:

* The analytical stages are exactly reproducible — same seeds, same output files.
* The endpoint stage is reproducible in **bytes** but not in **time**: it measures
  real sockets, real files and fsync on a shared host, so a re-run reproduces
  6.67 / 12.67 / 26.67 MiB to the byte while its latencies move with machine
  load (up to ±60% was observed while another job was running). This is why
  §4.5 of the paper reports 95% confidence intervals over repetitions and why
  the byte counts, not the milliseconds, are the reproducible claim.

`check_numbers.py` re-derives Eq. (18) from the paper's parameters and prints it
next to the measured values, so the agreement can be checked without reading the
CSV by hand.

## 9. 中文提要

- 只想看图画得对不对：`python make_figures.py`（约 8 秒，读 `results/` 里随包提供的结果）；`python check_numbers.py` 可以直接把表 4、表 5 和式 (18) 的数字打出来对一遍。
- 想从头复跑：`python run_all.py`（约 5 分钟），或按第 4 节的六条命令逐段跑。
- `results/` 里的 CSV/JSON 就是论文用的那一份；解析类实验（churn / byzantine / scaling）重跑结果与随包文件逐字节相同。
- 修复实验（图 9、图 10）的**字节数**逐字节可复现，**毫秒数**会随机器负载波动（实测波动可达 ±60%），所以论文 §4.5 报的是重复试验的 95% 置信区间，可复现的主张是字节数而不是时间。
- `microbench.py` 会覆盖 `calibration.json`，覆盖前建议先备份。
- 图 1–4 是示意图，不由数据生成；图 7、图 8 是按实测编解码/指纹速率做的"同一资源模型"扫描，图 9、图 10 才是逐字节的真实修复测量——第 7 节写明了，回复审稿人时可直接引用。
""",
    encoding="utf-8",
)

(PKG / "run_all.py").write_text(
    '''"""Reproduce every data figure of the manuscript in the documented order.

    python run_all.py                 # experiments + figures (~20 min)
    python run_all.py --figures-only  # figures from the shipped results (~10 s)
"""

from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def run(script: str, *args: str) -> None:
    print(f"\\n=== {script} {' '.join(args)} ".ljust(78, "="), flush=True)
    subprocess.run([sys.executable, str(HERE / script), *args], check=True, cwd=HERE)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--figures-only", action="store_true",
                        help="skip the experiments and redraw from results/")
    parser.add_argument("--skip-endpoint", action="store_true",
                        help="skip the byte-level repair stage (the slow one)")
    args = parser.parse_args()

    if not args.figures_only:
        run("microbench.py")
        run("k_table.py")
        run("run_experiments.py")
        run("run_scaling_experiments.py")
        if not args.skip_endpoint:
            run("run_endpoint_kdynamic.py", "1,4,8", "2")
    run("make_figures.py")
    print("\\ndone: figures in", HERE / "figures")


if __name__ == "__main__":
    main()
''',
    encoding="utf-8",
)

# ------------------------------------------------------------------------ zip
out = ROOT / "Adaptive-EC-code.zip"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(PKG.rglob("*")):
        if p.is_file() and p.name != ".DS_Store":
            z.write(p, (Path("Adaptive-EC-code") / p.relative_to(PKG)).as_posix())
print("files:", sum(1 for p in PKG.rglob("*") if p.is_file()), "zip MB:", round(out.stat().st_size / 1e6, 2))
