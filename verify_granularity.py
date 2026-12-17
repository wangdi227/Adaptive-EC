"""Cost of shard-level versus block-level verification under Byzantine nodes.

Regime A (per-shard tag, the scheme in this paper): each arriving shard is
checked against its descriptor tag, bad shards are dropped on arrival, and the
read stops as soon as k verified shards are held.  Cost is counted in shard
transfers and one decode.

Regime B (block-level check): the client takes k rows, decodes, and compares the
block with the committed hash.  On mismatch every row of that attempt is wasted
and a fresh k-subset is drawn.  Cost is k transfers per attempt and one decode
per attempt.

Both regimes run on the same membership: N nodes answering, k data shards,
b Byzantine nodes among them.
"""

from __future__ import annotations

import csv
import random
from math import comb
from pathlib import Path

BASE = Path(__file__).parent
OUT = BASE / "results" / "verify_granularity.csv"

DATA = {16: 6, 12: 5}
BAD_MAX = {16: 10, 12: 8}
TRIALS = 4000
SEEDS = 5
CAP = 20000


def read_tagged(rng, n, k, b):
    """Draw shards one at a time until k verified ones are held."""
    rows = list(range(n))
    rng.shuffle(rows)
    bad = set(rows[:b])
    good = 0
    transfers = 0
    for row in rows:
        transfers += 1
        if row not in bad:
            good += 1
        if good >= k:
            return transfers, 1, True
    return transfers, 1, False


def read_blockcheck(rng, n, k, b):
    """Draw k rows per attempt, decode, compare; retry on mismatch."""
    rows = list(range(n))
    attempts = 0
    while attempts < CAP:
        rng.shuffle(rows)
        bad = set(rows[:b])
        attempts += 1
        if not any(row in bad for row in rows[:k]):
            return k * attempts, attempts, True
    return k * attempts, attempts, False


def exact_tagged(n, k, b):
    return k * (n + 1) / (n - b + 1)


def exact_blockcheck(n, k, b):
    p = comb(n - b, k) / comb(n, k) if n - b >= k else 0.0
    if p == 0:
        return float("inf"), float("inf")
    return k / p, 1 / p


def main() -> None:
    rows = []
    for n, k in DATA.items():
        for b in range(0, BAD_MAX[n] + 1):
            tag_t = tag_succ = 0
            total = 0
            for seed in range(SEEDS):
                rng = random.Random(90_000 + seed)
                for _ in range(TRIALS // SEEDS):
                    t, d, ok = read_tagged(rng, n, k, b)
                    tag_t += t
                    tag_succ += ok
                    total += 1
            es, ed = exact_blockcheck(n, k, b)
            rows.append(
                {
                    "nodes": n,
                    "k": k,
                    "bad": b,
                    "bad_fraction": b / n,
                    "tag_shards": tag_t / total,
                    "tag_rounds": 1.0,
                    "tag_success": tag_succ / total,
                    "tag_shards_exact": exact_tagged(n, k, b),
                    "block_shards": es,
                    "block_rounds": ed,
                    "block_success": 1.0 if es != float("inf") else 0.0,
                }
            )
            print(
                f"n={n} b={b}: tag {tag_t / total:.2f} shards 1 round | "
                f"block {es:.1f} shards {ed:.2f} rounds"
            )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
