# Adaptive-EC — Latest Revision Code

Reference implementation, byte-accurate simulator, experiment drivers, and generated results for the revised manuscript *Adaptive-EC: A Dynamic Erasure-Coding Storage Framework for Permissioned Blockchains*.

This package is the latest working tree as of 22 December 2026.

## Requirements

- Python 3.10 or later
- `numpy==2.5.5`, `pandas==3.1.2`, `matplotlib==3.11.2`

```bash
python -m pip install -r requirements.txt
```

## Quick start

Redraw the current figures and print the reported numbers from the shipped CSV files:

```bash
python run_all.py --quick
```

Run all experiments and then regenerate the outputs:

```bash
python run_all.py
```

## Layout

- `gf256.py`, `codec.py`: GF(2^8) arithmetic, Reed–Solomon codec, homomorphic fingerprint
- `model.py`: analytic storage, read, repair and Byzantine-tolerance model
- `local_cluster.py`, `microbench.py`: loopback node harness and throughput calibration
- `run_experiments.py`, `run_scaling_experiments.py`, `run_endpoint_kdynamic.py`, `run_revision_experiments.py`: experiment drivers
- `make_figures.py`, `make_revision_figures.py`: figure generation. The updated `make_revision_figures.py` regenerates the four revised figures (manuscript Figs. 5, 6, 10 and 11): it removes Sia and Storj, adds Pyramid Codes and Han et al. MSR/MBR regenerating codes, and restores the Adaptive-EC tree-height 0-4 curves in Fig. 6. Its output files retain the internal names `Fig8(a)`, `Fig8(b)`, `Fig7` and `FigTolC`.
- `results/`: raw and summarised CSV/JSON data
- `figures/`: current generated figures; `figures_*`: retained intermediate figure variants

Some script-internal figure labels and the directory names `figures_revised`, `figures_matched`, and `figures_bft` follow earlier manuscript numbering. The files copied into the manuscript are those in `figures/`.
