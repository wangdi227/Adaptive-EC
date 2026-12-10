# Adaptive-EC

Reference implementation and result package for the manuscript **Adaptive-EC: tree-structured,
node-count-adaptive Reed–Solomon erasure coding for permissioned blockchains**.

The package contains the prototype codec, a byte-accurate simulator, the scripts that drive every
experiment in Section 4 of the paper, the raw and summarised results, and the nine data figures
(Figs. 4–12). Every one of those figures and both tables of Section 4 can be regenerated from this
directory, and the mapping from a figure to its script and its input file is given below.

Contents: [Requirements](#requirements) · [Quick start](#quick-start) · [Full reproduction](#full-reproduction) ·
[Layout](#layout) · [Figure map](#figure-map) · [Tables and inline numbers](#tables-and-inline-numbers) ·
[Seeds and determinism](#seeds-and-determinism) · [Verifying the package](#verifying-the-package) ·
[What the code does not do](#what-the-code-does-not-do) · [Citation](#citation) · [License](#license)

## Requirements

- Python 3.10 or later; the results in the paper were produced with 3.13.18 on Windows 11
- `numpy==2.5.5`, `pandas==3.1.2`, `matplotlib==3.11.2`

```bash
python -m pip install -r requirements.txt
```

No GPU, no external service and no network access are needed. The end-to-end repair experiment starts
its own node processes on `127.0.0.1`, so a few dozen loopback ports must be free; nothing leaves the
host. Everything runs on a single core apart from those node processes.

## Quick start

Redraw the manuscript data figures and print the numbers of Tables 4 and 5, from the results shipped in
`results/` — about 15 s:

```bash
python run_all.py --quick
```

## Full reproduction

Re-run every experiment and then redraw everything — about 7 minutes on the machine used for the
paper (Intel i7-7700K, 16 GB, Windows 11):

```bash
python run_all.py
```

The chain, with the wall-clock time each step took on that machine:

| Step | Script | Time |
| --- | --- | --- |
| Calibrate the host: encode, decode and fingerprint throughput | `microbench.py` | 9 s |
| Byzantine retrieval and churn sweeps, 100 nodes | `run_experiments.py` | 18 s |
| Block-size, node-count and BFT-comparison sweeps | `run_scaling_experiments.py` | 4 s |
| Repair of one shard on 8 nodes, 1/4/8 MiB, graceful and abrupt | `run_endpoint_kdynamic.py 1,4,8 2` | 235 s |
| `K(n,S)` on the grid and the level profile | `k_table.py` | <1 s |
| Sensitivity, storage trade-off, repeated and Byzantine churn (`churn_scaling_*`, the data of Fig. 9) | `run_revision_experiments.py` | 161 s |
| Core data figures | `make_figures.py` | 8 s |
| Churn and storage-tradeoff figures | `make_revision_figures.py` | 5 s |
| Print the numbers of Tables 4–5 and of the repair paragraph | `check_numbers.py` | 2 s |

Each script also runs on its own, from any working directory; by default
`run_endpoint_kdynamic.py` does the 8 MiB case with two repetitions, and its two positional
arguments are the block sizes in MiB and the repetition count.

`run_endpoint_experiments.py` is a separate, optional harness: the same 8-node loopback setup with
per-node link jitter, plus DSN-style baselines and the initial permissioned write. It takes several
minutes and writes `results/endpoint_raw.csv` and `results/endpoint_summary.csv`; no figure in the
paper reads those files, which is why they are not shipped. Use it with
`python run_endpoint_experiments.py --repetitions 5`.

## Layout

```
.
├── gf256.py                       GF(2^8) arithmetic
├── codec.py                       Reed–Solomon encoder/decoder, 128-bit linear homomorphic fingerprint
├── model.py                       analytic model: kappa(S), k_sec(n), tree repair cost per level
├── local_cluster.py               loopback-TCP node harness: one directory and one port per node
├── microbench.py                  measures the three throughputs -> results/calibration.json
├── run_experiments.py             Byzantine retrieval and churn sweeps
├── run_scaling_experiments.py     block-size, node-count and BFT-comparison sweeps
├── run_endpoint_kdynamic.py       repair cost against the k-dynamic bound (wall clock)
├── run_endpoint_experiments.py    optional jittered 8-node harness (not used by any figure)
├── run_revision_experiments.py    sensitivity, storage trade-off, repeated and Byzantine churn -> churn_scaling_*
├── k_table.py                     K(n,S) on the grid and the level profile -> results/k_table.json
├── make_figures.py                core data figures
├── _fig6.py                       Fig. 4, the shard-count selection panels
├── make_revision_figures.py       churn and storage-tradeoff figures
├── make_schematics.py             early matplotlib sketches of Figs. 1–3 (not the artwork in the paper)
├── check_numbers.py               prints Tables 4–5 and the repair paragraph
├── run_all.py                     the whole chain, or --quick for the figures only
├── results/                       raw and summarised results (CSV/JSON)
├── figures/                       data figures as the scripts draw them (PDF for LaTeX, PNG for reading); Fig11 is supplementary sensitivity output
├── MANIFEST.sha256                SHA-256 of every shipped file
├── requirements.txt
└── LICENSE
```

## Figure map

The file names predate the numbering of the manuscript, so they do not follow it. The table is the
authoritative mapping for the current manuscript.

| Paper | File in `figures/` | Function | Input |
| --- | --- | --- | --- |
| Fig. 4, shard-count selection | `Fig6.pdf` | `_fig6.py` | closed form in `model.py`, no file |
| Fig. 5, write latency | `Fig8a.pdf` | `make_figures.fig_latency` | `results/scaling_summary.csv` |
| Fig. 6, read latency | `Fig8b.pdf` | `make_figures.fig_latency` | `results/scaling_summary.csv` |
| Fig. 7, graceful repair | `Fig9.pdf` | `make_figures.fig_repair` | `results/endpoint_kdynamic_summary.csv` |
| Fig. 8, abrupt repair | `Fig10.pdf` | `make_figures.fig_repair` | `results/endpoint_kdynamic_summary.csv` |
| Fig. 9, repeated and concurrent churn | `Fig13.pdf` | `make_revision_figures.fig_churn` | `results/churn_scaling_raw.csv` |
| Fig. 10, storage efficiency | `Fig7.pdf` | `make_figures.fig_storage` | `results/scaling_summary.csv` |
| Fig. 11, storage against repair cost | `Fig12.pdf` | `make_revision_figures.fig_tradeoff` | `results/storage_tradeoff.csv` |
| Fig. 12, BFT comparison | `Fig5.pdf` | `make_figures.fig_bft` | `results/byzantine_systems_summary.csv` |

Figs. 1–3 are schematics. Fig. 1 was drawn for the manuscript; Figs. 2–3 are PDF exports of Visio
drawings and are not produced by any script here. In those two files the text and the lines are
vector, while the shaded blocks are embedded raster layers, so the shading stays soft at high zoom
and the labels do not. `make_schematics.py` holds earlier matplotlib sketches of the same layouts and
is kept only for provenance.

Raw files (`*_raw.csv`) hold one row per trial; `*_summary*.csv` hold the mean and the 95 % confidence
interval per configuration, which is what the plotting functions read.

## Tables and inline numbers

| Paper | Source | Regenerate with |
| --- | --- | --- |
| Table 4, `K(n,S)` on the grid | `results/k_table.json` | `k_table.py`, then `check_numbers.py` |
| Table 5, level profile | `results/k_table.json` | `k_table.py`, then `check_numbers.py` |
| §4.1, the three measured throughputs | `results/calibration.json` | `microbench.py` |
| §4.1, fingerprint cost per byte | `results/sha256_benchmark.json` | `microbench.py` |
| §4.7, success rate after departures | `results/byzantine_churn_summary.csv` | `run_revision_experiments.py` |

`check_numbers.py` prints Tables 4–5 and the repair paragraph next to the prediction of Eq. (18), so
the text and the tables can be compared without opening a spreadsheet.

## Seeds and determinism

| Quantity | Seed |
| --- | --- |
| Fingerprint tag keys, calibration payloads | `20260726` |
| Retrieval, churn and scaling sweeps (30 repetitions each) | seeds `0–29`, with link seeds derived as `20000 + s`, `40000 + s`, `700000 + s`, `900000 + s`, `910000 + s` |
| Churn scaling (10 repetitions) | the first 10 of those seeds |
| End-to-end repair | `20260726 + 101·rep + 1009·block_MiB` |

All randomness is seeded, including the per-node link heterogeneity (a bounded log-normal draw,
0.55–1.35 of the nominal rate with 1–8 ms RTT). Two consequences:

- **Bit-exact:** the analytic model and the simulator. `k_table.json` and the byte counts of every
  sweep reproduce identically on any machine, and so do the data figures once the calibration is
  the same.
- **Not bit-exact:** the two wall-clock measurements — the microbenchmark and the end-to-end repair
  runs behind Figs. 7–8 — and, through the calibration, the latencies of the simulator (its byte
  counts are unaffected). These differ by a few per cent between runs and between machines, which is
  why the paper quotes confidence intervals.

Redrawing a figure from a shipped summary file is therefore exact; re-running an experiment that
measures time is not. If you want the paper's numbers exactly, use the shipped `results/`.

## Verifying the package

`MANIFEST.sha256` lists the SHA-256 of every shipped file:

```bash
sha256sum -c MANIFEST.sha256          # Linux, macOS
```

```powershell
Get-Content MANIFEST.sha256 | ForEach-Object { $h, $f = $_ -split '  ', 2
  if ((Get-FileHash $f -Algorithm SHA256).Hash -ne $h.ToUpper()) { "MISMATCH $f" } }   # Windows
```

The manifest describes the package as shipped. Running any script overwrites the files it produces,
so verify on a fresh checkout rather than after a run.

## What the code does not do

- There is no consensus layer. Commit latency is excluded from every measurement, and where a
  scheme's safety depends on the consensus threshold the code applies that threshold explicitly
  rather than measuring it (§4.1 of the paper).
- The cluster is a single host with loopback sockets and shaped links. Per-node placement, network
  hardware and cross-datacentre effects are outside the scope of these experiments.
- The baselines (BFT-Store, Dynamic-EC, Filecoin, Sia, Storj) are modelled from their published code
  rates, repair procedures and failure thresholds, not re-implemented.
