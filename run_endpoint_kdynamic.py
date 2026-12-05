"""Trimmed byte-level endpoint repair experiment (8 MiB, unified k rule)."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import sys
import time

import pandas as pd

from run_endpoint_experiments import (
    DSN_METHODS,
    METHODS,
    _run_dsn_trial,
    _run_initial_write_trial,
    _run_trial,
    _summarize,
)

BLOCK_SIZES = (int(x) for x in sys.argv[1].split(",")) if len(sys.argv) > 1 else (8,)
REPS = int(sys.argv[2]) if len(sys.argv) > 2 else 2


def main() -> None:
    out = Path(__file__).resolve().parent / "results"
    root = out / "endpoint_tmp"
    root.mkdir(parents=True, exist_ok=True)
    trials = []
    t0 = time.time()
    for size in BLOCK_SIZES:
        for mode in ("graceful", "abrupt"):
            for method in METHODS:
                for rep in range(REPS):
                    tr = _run_trial(
                        repetition=rep,
                        block_size_mib=size,
                        method=method,
                        failure_mode=mode,
                        work_root=root,
                    )
                    trials.append(asdict(tr))
                    print(
                        f"{mode:8s} {size:2d} MiB {method:34s} "
                        f"{tr.latency_ms:8.1f} ms  net={tr.network_bytes/1048576:6.2f} MiB "
                        f"k={tr.initial_k}->{tr.repaired_k} ok={tr.success}",
                        flush=True,
                    )
        for method in METHODS:
            for rep in range(REPS):
                tr = _run_initial_write_trial(
                    repetition=rep,
                    block_size_mib=size,
                    method=method,
                    work_root=root,
                )
                trials.append(asdict(tr))
                print(
                    f"write    {size:2d} MiB {method:34s} {tr.latency_ms:8.1f} ms",
                    flush=True,
                )
        for method in DSN_METHODS:
            for rep in range(REPS):
                tr = _run_dsn_trial(
                    repetition=rep,
                    block_size_mib=size,
                    method=method,
                    work_root=root,
                )
                trials.append(asdict(tr))
                print(
                    f"abrupt   {size:2d} MiB {method:34s} {tr.latency_ms:8.1f} ms "
                    f"net={tr.network_bytes/1048576:6.2f} MiB",
                    flush=True,
                )
    raw = pd.DataFrame(trials)
    raw.to_csv(out / "endpoint_kdynamic_raw.csv", index=False)
    _summarize(raw).to_csv(out / "endpoint_kdynamic_summary.csv", index=False)
    print("elapsed", round(time.time() - t0, 1), "s; trials", len(raw))


if __name__ == "__main__":
    main()
