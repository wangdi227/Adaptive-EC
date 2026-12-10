"""One-command reproduction of every result in the paper.

Runs the scripts in dependency order, each in its own process so that a failure
is reported against the step that caused it.  Results land in results/, figures
in figures/.  Pass --quick to redraw the figures from the shipped CSVs.
"""

from __future__ import annotations

import shlex
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent

STEPS = [
    ("calibrate this machine (microbench)", "microbench.py"),
    ("retrieval and churn sweeps", "run_experiments.py"),
    ("scaling and churn-scaling sweeps", "run_scaling_experiments.py"),
    ("repair cost against the k-dynamic bound", "run_endpoint_kdynamic.py 1,4,8 2"),
    ("table of k and the level profile", "k_table.py"),
    ("sensitivity, storage trade-off, Byzantine churn", "run_revision_experiments.py"),
    ("core data figures", "make_figures.py"),
    ("Fig. 4, shard-count selection", "_fig6.py"),
    ("churn and storage-tradeoff figures", "make_revision_figures.py"),
    ("the numbers of Tables 4-5", "check_numbers.py"),
]

QUICK = [
    ("core data figures", "make_figures.py"),
    ("Fig. 4, shard-count selection", "_fig6.py"),
    ("churn and storage-tradeoff figures", "make_revision_figures.py"),
    ("the numbers of Tables 4-5", "check_numbers.py"),
]


def run(steps: list[tuple[str, str]]) -> int:
    total = time.perf_counter()
    for label, command in steps:
        start = time.perf_counter()
        argv = shlex.split(command)
        print(f"[{command}] {label}", flush=True)
        code = subprocess.call([sys.executable, str(HERE / argv[0]), *argv[1:]], cwd=HERE)
        if code != 0:
            print(f"  failed with exit code {code}")
            return code
        print(f"  done in {time.perf_counter() - start:.1f} s", flush=True)
    print(f"total {time.perf_counter() - total:.1f} s")
    return 0


def main() -> int:
    quick = "--quick" in sys.argv[1:]
    return run(QUICK if quick else STEPS)


if __name__ == "__main__":
    raise SystemExit(main())
