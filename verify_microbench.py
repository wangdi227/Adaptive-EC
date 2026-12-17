"""Per-shard verification cost: fingerprint vs hash vs signature vs Merkle path.

All timings are on one machine, one core, warm-up included in the loop count.
Sizes follow the paper's parameters: 1 MiB block, k=6 data rows, so a shard is
about 170 KiB; Sia piece (4 MiB) is timed separately for the leaf hash.
"""

from __future__ import annotations

import hashlib
import statistics
import time

import numpy as np


SHARD = 1024 * 1024 // 6
PIECE = 4 * 1024 * 1024
REPS = 400


def timeit(fn, reps=REPS):
    samples = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - t0) * 1e6)
    return statistics.median(samples)


def fingerprint_cost(data, coeffs):
    """GF(2^64)-style linear fingerprint: one pass of multiply-xor."""
    a = np.frombuffer(data[: len(data) // 8 * 8], dtype=np.uint64)
    return np.bitwise_xor.reduce(a * coeffs[: a.size])


def main() -> None:
    rng = np.random.default_rng(7)
    data = rng.integers(0, 256, SHARD, dtype=np.uint8).tobytes()
    piece = rng.integers(0, 256, PIECE, dtype=np.uint8).tobytes()
    coeffs = rng.integers(0, 2**63, SHARD // 8 + 1, dtype=np.uint64)


    leaf = hashlib.sha256(piece).digest()
    path = [hashlib.sha256(bytes([i]) + leaf).digest() for i in range(6)]

    print(f"shard {SHARD//1024} KiB, piece {PIECE//1024//1024} MiB")
    print(f"fingerprint over shard      {timeit(lambda: fingerprint_cost(data, coeffs)):8.1f} us")
    print(f"sha256 over shard           {timeit(lambda: hashlib.sha256(data).digest()):8.1f} us")
    print(f"sha256 over 4 MiB piece     {timeit(lambda: hashlib.sha256(piece).digest(), 60):8.1f} us")
    print(f"merkle path, 6 nodes        {timeit(lambda: [hashlib.sha256(p + leaf).digest() for p in path]):8.1f} us")


if __name__ == "__main__":
    main()


