"""Print the numbers of Tables 4-5 and of the repair paragraph, and compare the
measured byte counts with Eq. (18) of the manuscript."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
MIB = 1024 * 1024


def main() -> None:
    levels = json.load(open(HERE / "results" / "k_table.json"))["levels"]
    print("Table 5 — level profile (n0 = 50, S_B = 100 MiB)")
    print("  l   n    S(MiB)   kappa    k_sec  k    shard     layer(MiB)  n/k")
    for r in levels:
        print(
            f"  {r['level']}  {r['n']:>3}  {r['source_mib']:>8.3f}  {r['kappa']!s:>7}"
            f"  {r['k_sec']:>5}  {r['k']:>3}  {r['shard_kib']:>7.2f} KiB"
            f"  {r['layer_stored_mib']:>8.2f}  {r['amplification']:>5.2f}"
        )

    grid = json.load(open(HERE / "results" / "k_table.json"))["grid"]
    print("\nTable 4 — K(n,S) on the grid (subset shown in the paper)")
    for key in ("10_5", "20_5", "40_5", "60_20", "100_100"):
        g = grid[key]
        print(f"  n={g['n']:>3} S={g['S_mib']:>4} MiB  kappa={g['kappa']}  "
              f"k_sec={g['k_sec']}  k={g['k']}  ({g['regime']})")

    df = pd.read_csv(HERE / "results" / "endpoint_kdynamic_summary.csv")
    net = df[df.metric == "network_bytes"]
    lat = df[df.metric == "latency_ms"]
    print("\nRepair of an 8 MiB block on eight nodes (measured, MiB / s)")
    for mode in ("graceful", "abrupt"):
        for method in ("Adaptive-EC tree repair", "BFT-Store-style full re-encode"):
            row = net[(net.failure_mode == mode) & (net.method == method)
                      & (net.block_size_mib == 8)].iloc[0]
            t = lat[(lat.failure_mode == mode) & (lat.method == method)
                    & (lat.block_size_mib == 8)].iloc[0]
            print(f"  {mode:8s} {method:34s} {row['mean'] / MIB:7.2f} MiB  "
                  f"{t['mean'] / 1000:6.2f} s")

    # Eq. (18) with the paper's parameters
    s_b, k0, k1, n1, n0 = 8, 4, 3, 7, 8
    s0 = s_b / k0            # shard size of the root group
    m1 = n1 / k1             # amplification of the repair level
    print("\nEq. (18):  leave = (1+m1)s0 = {:.2f} MiB;  "
          "fail = (4+m1)s0 = {:.2f} MiB;  full re-encode = {:.2f} MiB".format(
              (1 + m1) * s0, (k0 + m1) * s0, s_b * n1 / k1 + s_b))


if __name__ == "__main__":
    main()
