"""Print the integer-programme table for K(n, S) and the level-wise k profile."""

from __future__ import annotations

import json
import math
from pathlib import Path

from model import MIB, adaptive_k, k_opt_real, k_security_bound

NODES = (10, 20, 30, 40, 50, 60, 70, 80, 90, 100)
SIZES_MIB = (5, 10, 20, 50, 100, 200)


def crossover_mib(n: int) -> float:
    c = 0.5 * 1.5 * 0.1
    denom = 0.5 * n - 0.5 * 1.5 / (1e9 / 8) * MIB
    return c * k_security_bound(n) ** 2 / denom


def main() -> None:
    out = {}
    print("n   S(MiB)  kappa    k_sec  k   regime")
    for n in NODES:
        for s in SIZES_MIB:
            S = int(s * MIB)
            kap = k_opt_real(n, S)
            ksec = k_security_bound(n)
            k = adaptive_k(n, S)
            regime = "security-bound" if k == ksec else "cost-bound"
            print(
                f"{n:>3} {s:>6} {kap:8.2f} {ksec:>6} {k:>3}  {regime}"
            )
            out[f"{n}_{s}"] = {
                "n": n,
                "S_mib": s,
                "kappa": None if math.isinf(kap) else round(kap, 3),
                "k_sec": ksec,
                "k": k,
                "regime": regime,
            }
    print("\ncrossover S*(n) in MiB:")
    for n in NODES:
        print(f"  n={n:>3}  S*={crossover_mib(n):6.2f} MiB")

    # level-wise profile for the churn scenario n0 = 50, S_B = 100 MiB
    print("\nlevel-wise profile (n0=50, S_B=100 MiB, one departure per level):")
    n, size = 50, 100 * MIB
    profile = []
    for level in range(5):
        k = adaptive_k(n, size)
        ksec = k_security_bound(n)
        shard = -(-size // k)
        profile.append(
            {
                "level": level,
                "n": n,
                "source_mib": round(size / MIB, 3),
                "k": k,
                "k_sec": ksec,
                "kappa": None
                if math.isinf(k_opt_real(n, size))
                else round(k_opt_real(n, size), 2),
                "shard_kib": round(shard / 1024, 2),
                "layer_stored_mib": round(n * shard / MIB, 2),
                "amplification": round(n / k, 2),
            }
        )
        print(
            f"  L{level}: n={n:>2} S={size/MIB:8.3f} MiB k={k:>2} (k_sec={ksec:>2}) "
            f"shard={shard/1024:7.2f} KiB layer={n*shard/MIB:7.2f} MiB amp={n/k:5.2f}"
        )
        size = shard
        n -= 1

    out_dir = Path(__file__).resolve().parent / "results"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "k_table.json").write_text(
        json.dumps({"grid": out, "levels": profile}, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
