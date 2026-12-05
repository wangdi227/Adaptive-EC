"""Byte-level correctness tests and host calibration for the event model."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
import random
import statistics
import time

import numpy as np

from codec import LinearHomomorphicFingerprint, ReedSolomonCodec
from gf256 import systematic_generator_matrix
from model import MIB


def _timed(callable_):
    start = time.perf_counter()
    value = callable_()
    return value, time.perf_counter() - start


def run_microbench(
    output_dir: Path,
    *,
    sizes_mib: tuple[int, ...] = (1, 4),
    repetitions: int = 5,
    seed: int = 20260726,
) -> dict[str, float]:
    output_dir.mkdir(parents=True, exist_ok=True)
    codec = ReedSolomonCodec()
    fingerprint = LinearHomomorphicFingerprint(tag_bytes=16, seed=seed)
    rng = np.random.default_rng(seed)
    chooser = random.Random(seed)
    rows: list[dict[str, object]] = []

    for size_mib in sizes_mib:
        for repetition in range(repetitions):
            payload = rng.integers(
                0, 256, size=size_mib * MIB, dtype=np.uint8
            ).tobytes()
            payload_digest = hashlib.sha256(payload).hexdigest()

            stripe, encode_s = _timed(lambda: codec.encode(payload, n=10, k=6))
            selected = sorted(chooser.sample(range(stripe.n), stripe.k))
            recovered, decode_s = _timed(
                lambda: codec.decode(
                    {index: stripe.shards[index] for index in selected},
                    n=stripe.n,
                    k=stripe.k,
                    original_size=stripe.original_size,
                )
            )

            source_tags, source_tag_s = _timed(
                lambda: [
                    fingerprint.tag(stripe.shards[index])
                    for index in range(stripe.k)
                ]
            )
            generator = systematic_generator_matrix(stripe.n, stripe.k)
            expected_tags = [
                fingerprint.combine(source_tags, generator[index])
                for index in range(stripe.n)
            ]
            actual_tags, verify_all_s = _timed(
                lambda: [fingerprint.tag(shard) for shard in stripe.shards]
            )

            corrupt_index = chooser.randrange(stripe.n)
            corrupt = bytearray(stripe.shards[corrupt_index])
            corrupt[chooser.randrange(len(corrupt))] ^= 0xA5
            corrupt_rejected = not fingerprint.verify(
                bytes(corrupt), expected_tags[corrupt_index]
            )
            rows.append(
                {
                    "seed": seed,
                    "size_mib": size_mib,
                    "repetition": repetition,
                    "n": stripe.n,
                    "k": stripe.k,
                    "shard_size_bytes": stripe.shard_size,
                    "selected_indices": ";".join(map(str, selected)),
                    "encode_s": encode_s,
                    "decode_s": decode_s,
                    "source_tag_s": source_tag_s,
                    "verify_all_s": verify_all_s,
                    "encoded_bytes": sum(map(len, stripe.shards)),
                    "payload_sha256": payload_digest,
                    "recovered_sha256": hashlib.sha256(recovered).hexdigest(),
                    "recovery_correct": recovered == payload,
                    "homomorphism_correct": expected_tags == actual_tags,
                    "corrupt_rejected": corrupt_rejected,
                }
            )

    raw_path = output_dir / "microbench_raw.csv"
    with raw_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    if not all(
        row["recovery_correct"]
        and row["homomorphism_correct"]
        and row["corrupt_rejected"]
        for row in rows
    ):
        raise RuntimeError("byte-level correctness gate failed")

    encode_rates = [
        float(row["size_mib"]) / float(row["encode_s"]) for row in rows
    ]
    decode_rates = [
        float(row["size_mib"]) / float(row["decode_s"]) for row in rows
    ]
    fingerprint_rates = [
        (float(row["encoded_bytes"]) / MIB) / float(row["verify_all_s"])
        for row in rows
    ]
    calibration = {
        "seed": seed,
        "n": 10,
        "k": 6,
        "tag_bytes": fingerprint.tag_bytes,
        "repetitions": repetitions,
        "sizes_mib": list(sizes_mib),
        "encode_mib_s_median": statistics.median(encode_rates),
        "decode_mib_s_median": statistics.median(decode_rates),
        "fingerprint_mib_s_median": statistics.median(fingerprint_rates),
        "correctness_trials": len(rows),
        "all_recoveries_correct": True,
        "all_homomorphic_tags_correct": True,
        "all_corruptions_rejected": True,
        "fingerprint_security_note": (
            "Experimental 128-bit linear fingerprint over GF(2^8); "
            "algebra/cost prototype, not a formal security proof."
        ),
    }
    with (output_dir / "calibration.json").open("w", encoding="utf-8") as handle:
        json.dump(calibration, handle, indent=2)
    return calibration


if __name__ == "__main__":
    run_microbench(Path(__file__).resolve().parent / "results")

