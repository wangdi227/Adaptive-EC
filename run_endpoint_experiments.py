"""Run real TCP, fsync, Reed-Solomon, and fingerprint repair experiments."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import hashlib
import math
from pathlib import Path
import shutil
from statistics import NormalDist
import tempfile
import time

import numpy as np
import pandas as pd

from codec import LinearHomomorphicFingerprint, ReedSolomonCodec
from local_cluster import LocalCluster
from model import adaptive_k, bft_store_k, dynamic_ec_k


MIB = 1024 * 1024
METHODS = (
    "Adaptive-EC tree repair",
    "BFT-Store-style full re-encode",
    "Dynamic-EC (middle risk)",
)
DSN_METHODS = (
    "Sia-style RS repair (10/30)",
    "Storj-style RS repair (29/80)",
    "Filecoin-style replica copy (no PoRep)",
)


@dataclass
class Trial:
    repetition: int
    seed: int
    method: str
    comparison_scope: str
    failure_mode: str
    block_size_mib: int
    initial_n: int
    initial_k: int
    repaired_n: int
    repaired_k: int
    latency_ms: float
    network_bytes: int
    bytes_read: int
    bytes_written: int
    fingerprint_bytes: int
    success: bool
    recovered_sha256: str
    expected_sha256: str
    model_type: str = "single-host TCP endpoints with file fsync"


def _get_verified(
    cluster: LocalCluster,
    node: int,
    key: str,
    expected_tag: bytes,
    fingerprint: LinearHomomorphicFingerprint,
) -> tuple[bytes, int]:
    result = cluster.get(node, key)
    if not fingerprint.verify(result.payload, expected_tag):
        raise ValueError(f"fingerprint rejection for node {node}")
    return result.payload, result.bytes_read


def _put_stripe(
    cluster: LocalCluster,
    nodes: list[int],
    key_prefix: str,
    shards: tuple[bytes, ...],
    fingerprint: LinearHomomorphicFingerprint,
) -> tuple[int, int]:
    written = 0
    fingerprint_bytes = 0
    for index, (node, shard) in enumerate(zip(nodes, shards)):
        fingerprint.tag(shard)
        fingerprint_bytes += len(shard)
        written += cluster.put(node, f"{key_prefix}-{index}.bin", shard).bytes_written
    return written, fingerprint_bytes


def _root_material(
    cluster: LocalCluster,
    payload: bytes,
    codec: ReedSolomonCodec,
    fingerprint: LinearHomomorphicFingerprint,
    n: int,
    k: int,
) -> tuple[tuple[bytes, ...], tuple[bytes, ...]]:
    stripe = codec.encode(payload, n=n, k=k)
    tags = tuple(fingerprint.tag(shard) for shard in stripe.shards)
    for node, shard in enumerate(stripe.shards):
        cluster.put(node, "root.bin", shard)
    return stripe.shards, tags


def _fetch_root_for_decode(
    cluster: LocalCluster,
    tags: tuple[bytes, ...],
    *,
    excluded_node: int | None,
    k: int,
    fingerprint: LinearHomomorphicFingerprint,
) -> tuple[dict[int, bytes], int, int]:
    chosen: dict[int, bytes] = {}
    bytes_read = 0
    verified_bytes = 0
    for node in range(len(tags)):
        if node == excluded_node:
            continue
        shard, count = _get_verified(
            cluster, node, "root.bin", tags[node], fingerprint
        )
        chosen[node] = shard
        bytes_read += count
        verified_bytes += len(shard)
        if len(chosen) == k:
            break
    return chosen, bytes_read, verified_bytes


def _run_trial(
    *,
    repetition: int,
    block_size_mib: int,
    method: str,
    failure_mode: str,
    work_root: Path,
) -> Trial:
    seed = 20260726 + repetition * 101 + block_size_mib * 1009
    rng = np.random.default_rng(seed)
    payload = rng.integers(
        0, 256, size=block_size_mib * MIB, dtype=np.uint8
    ).tobytes()
    expected_hash = hashlib.sha256(payload).hexdigest()
    codec = ReedSolomonCodec()
    fingerprint = LinearHomomorphicFingerprint(tag_bytes=16, seed=seed)
    initial_n = 8
    initial_k = adaptive_k(initial_n, block_size_mib * MIB)
    repaired_n = initial_n - 1
    failed_node = initial_n - 1
    trial_root = Path(
        tempfile.mkdtemp(
            prefix=f"trial-{repetition}-{block_size_mib}-",
            dir=work_root,
        )
    )
    bytes_read = 0
    bytes_written = 0
    fingerprint_bytes = 0
    recovered = b""
    repair_valid = True
    repaired_k = 0
    latency_ms = math.nan
    try:
        with LocalCluster(trial_root, initial_n) as cluster:
            root_shards, root_tags = _root_material(
                cluster, payload, codec, fingerprint, initial_n, initial_k
            )
            if failure_mode == "abrupt":
                cluster.fail(failed_node)

            start = time.perf_counter()
            if method == "Adaptive-EC tree repair":
                repaired_k = adaptive_k(repaired_n, -(-(block_size_mib * MIB) // initial_k))
                if failure_mode == "graceful":
                    source, count = _get_verified(
                        cluster,
                        failed_node,
                        "root.bin",
                        root_tags[failed_node],
                        fingerprint,
                    )
                    bytes_read += count
                    fingerprint_bytes += len(source)
                else:
                    selected, count, verified = _fetch_root_for_decode(
                        cluster,
                        root_tags,
                        excluded_node=failed_node,
                        k=initial_k,
                        fingerprint=fingerprint,
                    )
                    bytes_read += count
                    fingerprint_bytes += verified
                    decoded = codec.decode(
                        selected,
                        n=initial_n,
                        k=initial_k,
                        original_size=len(payload),
                    )
                    source = codec.encode(
                        decoded, n=initial_n, k=initial_k
                    ).shards[failed_node]
                child = codec.encode(source, n=repaired_n, k=repaired_k)
                count, tagged = _put_stripe(
                    cluster,
                    list(range(repaired_n)),
                    "repair",
                    child.shards,
                    fingerprint,
                )
                bytes_written += count
                fingerprint_bytes += tagged
                latency_ms = (time.perf_counter() - start) * 1000
                child_parts: dict[int, bytes] = {}
                for node in range(repaired_k):
                    result = cluster.get(node, f"repair-{node}.bin")
                    child_parts[node] = result.payload
                restored_source = codec.decode(
                    child_parts,
                    n=repaired_n,
                    k=repaired_k,
                    original_size=len(source),
                )
                repair_valid = restored_source == source
                verification_roots = {
                    index: root_shards[index]
                    for index in range(initial_n)
                    if index != failed_node
                }
                recovered = codec.decode(
                    verification_roots,
                    n=initial_n,
                    k=initial_k,
                    original_size=len(payload),
                )
            else:
                selected, count, verified = _fetch_root_for_decode(
                    cluster,
                    root_tags,
                    excluded_node=failed_node if failure_mode == "abrupt" else None,
                    k=initial_k,
                    fingerprint=fingerprint,
                )
                bytes_read += count
                fingerprint_bytes += verified
                recovered = codec.decode(
                    selected,
                    n=initial_n,
                    k=initial_k,
                    original_size=len(payload),
                )
                repaired_k = (
                    bft_store_k(repaired_n)
                    if method == "BFT-Store-style full re-encode"
                    else dynamic_ec_k(repaired_n, "middle")
                )
                replacement = codec.encode(
                    recovered, n=repaired_n, k=repaired_k
                )
                count, tagged = _put_stripe(
                    cluster,
                    list(range(repaired_n)),
                    "repair",
                    replacement.shards,
                    fingerprint,
                )
                bytes_written += count
                fingerprint_bytes += tagged
                latency_ms = (time.perf_counter() - start) * 1000
    finally:
        shutil.rmtree(trial_root, ignore_errors=True)

    recovered_hash = hashlib.sha256(recovered).hexdigest() if recovered else ""
    return Trial(
        repetition=repetition,
        seed=seed,
        method=method,
        comparison_scope="shrinking permissioned membership",
        failure_mode=failure_mode,
        block_size_mib=block_size_mib,
        initial_n=initial_n,
        initial_k=initial_k,
        repaired_n=repaired_n,
        repaired_k=repaired_k,
        latency_ms=latency_ms,
        network_bytes=bytes_read + bytes_written,
        bytes_read=bytes_read,
        bytes_written=bytes_written,
        fingerprint_bytes=fingerprint_bytes,
        success=repair_valid and recovered_hash == expected_hash,
        recovered_sha256=recovered_hash,
        expected_sha256=expected_hash,
    )


def _run_initial_write_trial(
    *,
    repetition: int,
    block_size_mib: int,
    method: str,
    work_root: Path,
) -> Trial:
    """Measure initial encode, fingerprint, TCP transfer, and fsync placement."""
    seed = 20260726 + repetition * 101 + block_size_mib * 1009
    rng = np.random.default_rng(seed)
    payload = rng.integers(
        0, 256, size=block_size_mib * MIB, dtype=np.uint8
    ).tobytes()
    expected_hash = hashlib.sha256(payload).hexdigest()
    codec = ReedSolomonCodec()
    fingerprint = LinearHomomorphicFingerprint(tag_bytes=16, seed=seed)
    initial_n = 8
    if method == "Adaptive-EC tree repair":
        initial_k = adaptive_k(initial_n, block_size_mib * MIB)
    elif method == "BFT-Store-style full re-encode":
        initial_k = bft_store_k(initial_n)
    else:
        initial_k = dynamic_ec_k(initial_n, "middle")
    trial_root = Path(
        tempfile.mkdtemp(
            prefix=f"write-{repetition}-{block_size_mib}-",
            dir=work_root,
        )
    )
    bytes_written = 0
    fingerprint_bytes = 0
    recovered = b""
    latency_ms = math.nan
    try:
        with LocalCluster(trial_root, initial_n) as cluster:
            start = time.perf_counter()
            stripe = codec.encode(payload, n=initial_n, k=initial_k)
            bytes_written, fingerprint_bytes = _put_stripe(
                cluster,
                list(range(initial_n)),
                "initial",
                stripe.shards,
                fingerprint,
            )
            latency_ms = (time.perf_counter() - start) * 1000

            # Correctness verification is intentionally outside the timed path.
            selected = {
                index: cluster.get(index, f"initial-{index}.bin").payload
                for index in range(initial_k)
            }
            recovered = codec.decode(
                selected,
                n=initial_n,
                k=initial_k,
                original_size=len(payload),
            )
    finally:
        shutil.rmtree(trial_root, ignore_errors=True)

    recovered_hash = hashlib.sha256(recovered).hexdigest() if recovered else ""
    return Trial(
        repetition=repetition,
        seed=seed,
        method=method,
        comparison_scope="initial permissioned write",
        failure_mode="initial_write",
        block_size_mib=block_size_mib,
        initial_n=initial_n,
        initial_k=initial_k,
        repaired_n=initial_n,
        repaired_k=initial_k,
        latency_ms=latency_ms,
        network_bytes=bytes_written,
        bytes_read=0,
        bytes_written=bytes_written,
        fingerprint_bytes=fingerprint_bytes,
        success=recovered_hash == expected_hash,
        recovered_sha256=recovered_hash,
        expected_sha256=expected_hash,
        model_type=(
            "single-host initial encode/fingerprint/TCP/fsync placement; "
            "excludes consensus commit"
        ),
    )


def _run_dsn_trial(
    *,
    repetition: int,
    block_size_mib: int,
    method: str,
    work_root: Path,
) -> Trial:
    seed = 20260726 + repetition * 101 + block_size_mib * 1009
    rng = np.random.default_rng(seed)
    payload = rng.integers(
        0, 256, size=block_size_mib * MIB, dtype=np.uint8
    ).tobytes()
    expected_hash = hashlib.sha256(payload).hexdigest()
    codec = ReedSolomonCodec()
    fingerprint = LinearHomomorphicFingerprint(tag_bytes=16, seed=seed)
    if method.startswith("Sia"):
        initial_n, initial_k = 30, 10
    elif method.startswith("Storj"):
        initial_n, initial_k = 80, 29
    else:
        initial_n, initial_k = 3, 1
    failed_node = initial_n - 1
    replacement_node = initial_n
    trial_root = Path(
        tempfile.mkdtemp(
            prefix=f"dsn-{repetition}-{block_size_mib}-",
            dir=work_root,
        )
    )
    bytes_read = 0
    bytes_written = 0
    fingerprint_bytes = 0
    recovered = b""
    repair_valid = False
    latency_ms = math.nan
    try:
        with LocalCluster(trial_root, initial_n + 1) as cluster:
            if method.startswith("Filecoin"):
                replica_tag = fingerprint.tag(payload)
                for node in range(initial_n):
                    cluster.put(node, "replica.bin", payload)
                cluster.fail(failed_node)
                start = time.perf_counter()
                source, count = _get_verified(
                    cluster, 0, "replica.bin", replica_tag, fingerprint
                )
                bytes_read += count
                fingerprint_bytes += len(source)
                fingerprint.tag(source)
                fingerprint_bytes += len(source)
                bytes_written += cluster.put(
                    replacement_node, "replica.bin", source
                ).bytes_written
                latency_ms = (time.perf_counter() - start) * 1000
                recovered = cluster.get(replacement_node, "replica.bin").payload
                repair_valid = recovered == payload
            else:
                root_shards, root_tags = _root_material(
                    cluster,
                    payload,
                    codec,
                    fingerprint,
                    initial_n,
                    initial_k,
                )
                cluster.fail(failed_node)
                start = time.perf_counter()
                selected, count, verified = _fetch_root_for_decode(
                    cluster,
                    root_tags,
                    excluded_node=failed_node,
                    k=initial_k,
                    fingerprint=fingerprint,
                )
                bytes_read += count
                fingerprint_bytes += verified
                recovered = codec.decode(
                    selected,
                    n=initial_n,
                    k=initial_k,
                    original_size=len(payload),
                )
                repaired_shard = codec.encode_shard(
                    recovered,
                    n=initial_n,
                    k=initial_k,
                    index=failed_node,
                )
                fingerprint.tag(repaired_shard)
                fingerprint_bytes += len(repaired_shard)
                bytes_written += cluster.put(
                    replacement_node, "repair.bin", repaired_shard
                ).bytes_written
                latency_ms = (time.perf_counter() - start) * 1000
                repair_valid = (
                    cluster.get(replacement_node, "repair.bin").payload
                    == root_shards[failed_node]
                )
    finally:
        shutil.rmtree(trial_root, ignore_errors=True)

    recovered_hash = hashlib.sha256(recovered).hexdigest() if recovered else ""
    return Trial(
        repetition=repetition,
        seed=seed,
        method=method,
        comparison_scope="native replacement-node repair",
        failure_mode="abrupt",
        block_size_mib=block_size_mib,
        initial_n=initial_n,
        initial_k=initial_k,
        repaired_n=initial_n,
        repaired_k=initial_k,
        latency_ms=latency_ms,
        network_bytes=bytes_read + bytes_written,
        bytes_read=bytes_read,
        bytes_written=bytes_written,
        fingerprint_bytes=fingerprint_bytes,
        success=repair_valid and recovered_hash == expected_hash,
        recovered_sha256=recovered_hash,
        expected_sha256=expected_hash,
        model_type=(
            "single-host native-ratio TCP/fsync mechanism; "
            "excludes Sia encryption, Storj Satellite, and Filecoin PoRep"
        ),
    )


def _summarize(raw: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    group_columns = [
        "comparison_scope",
        "method",
        "failure_mode",
        "block_size_mib",
    ]
    for keys, group in raw.groupby(group_columns, sort=False):
        for metric in (
            "latency_ms",
            "network_bytes",
            "bytes_read",
            "bytes_written",
            "fingerprint_bytes",
            "success",
        ):
            values = group[metric].astype(float).to_numpy()
            mean = float(values.mean())
            std = float(values.std(ddof=1)) if len(values) > 1 else 0.0
            half = (
                NormalDist().inv_cdf(0.975) * std / math.sqrt(len(values))
                if len(values) > 1
                else 0.0
            )
            rows.append(
                {
                    "comparison_scope": keys[0],
                    "method": keys[1],
                    "failure_mode": keys[2],
                    "block_size_mib": keys[3],
                    "metric": metric,
                    "mean": mean,
                    "std": std,
                    "ci95_low": mean - half,
                    "ci95_high": mean + half,
                    "sample_count": len(values),
                }
            )
    return pd.DataFrame(rows)


def run(results_dir: Path, repetitions: int = 5) -> tuple[Path, Path]:
    results_dir.mkdir(parents=True, exist_ok=True)
    temporary_root = results_dir / "endpoint_tmp"
    temporary_root.mkdir(exist_ok=True)
    trials: list[dict[str, object]] = []
    total = (len(METHODS) * 3 + len(DSN_METHODS)) * 3 * repetitions
    done = 0
    try:
        for block_size_mib in (1, 4, 8):
            for failure_mode in ("graceful", "abrupt"):
                for method in METHODS:
                    for repetition in range(repetitions):
                        trial = _run_trial(
                            repetition=repetition,
                            block_size_mib=block_size_mib,
                            method=method,
                            failure_mode=failure_mode,
                            work_root=temporary_root,
                        )
                        trials.append(asdict(trial))
                        done += 1
                        print(
                            f"[{done:03d}/{total}] {failure_mode:8s} "
                            f"{block_size_mib:2d} MiB {method}: "
                            f"{trial.latency_ms:.1f} ms",
                            flush=True,
                        )
        for block_size_mib in (1, 4, 8):
            for method in METHODS:
                for repetition in range(repetitions):
                    trial = _run_initial_write_trial(
                        repetition=repetition,
                        block_size_mib=block_size_mib,
                        method=method,
                        work_root=temporary_root,
                    )
                    trials.append(asdict(trial))
                    done += 1
                    print(
                        f"[{done:03d}/{total}] write     "
                        f"{block_size_mib:2d} MiB {method}: "
                        f"{trial.latency_ms:.1f} ms",
                        flush=True,
                    )
        for block_size_mib in (1, 4, 8):
            for method in DSN_METHODS:
                for repetition in range(repetitions):
                    trial = _run_dsn_trial(
                        repetition=repetition,
                        block_size_mib=block_size_mib,
                        method=method,
                        work_root=temporary_root,
                    )
                    trials.append(asdict(trial))
                    done += 1
                    print(
                        f"[{done:03d}/{total}] native    "
                        f"{block_size_mib:2d} MiB {method}: "
                        f"{trial.latency_ms:.1f} ms",
                        flush=True,
                    )
    finally:
        shutil.rmtree(temporary_root, ignore_errors=True)
    raw = pd.DataFrame(trials)
    summary = _summarize(raw)
    raw_path = results_dir / "endpoint_raw.csv"
    summary_path = results_dir / "endpoint_summary.csv"
    raw.to_csv(raw_path, index=False)
    summary.to_csv(summary_path, index=False)
    return raw_path, summary_path


def run_initial_writes(
    results_dir: Path,
    repetitions: int = 5,
) -> tuple[Path, Path]:
    """Append/replace initial-write trials without rerunning long repair trials."""
    results_dir.mkdir(parents=True, exist_ok=True)
    temporary_root = results_dir / "endpoint_write_tmp"
    temporary_root.mkdir(exist_ok=True)
    new_trials: list[dict[str, object]] = []
    total = len(METHODS) * 3 * repetitions
    done = 0
    try:
        for block_size_mib in (1, 4, 8):
            for method in METHODS:
                for repetition in range(repetitions):
                    trial = _run_initial_write_trial(
                        repetition=repetition,
                        block_size_mib=block_size_mib,
                        method=method,
                        work_root=temporary_root,
                    )
                    new_trials.append(asdict(trial))
                    done += 1
                    print(
                        f"[{done:03d}/{total}] write     "
                        f"{block_size_mib:2d} MiB {method}: "
                        f"{trial.latency_ms:.1f} ms",
                        flush=True,
                    )
    finally:
        shutil.rmtree(temporary_root, ignore_errors=True)

    raw_path = results_dir / "endpoint_raw.csv"
    if raw_path.exists():
        existing = pd.read_csv(raw_path)
        existing = existing[
            existing["comparison_scope"] != "initial permissioned write"
        ]
        raw = pd.concat(
            [existing, pd.DataFrame(new_trials)],
            ignore_index=True,
        )
    else:
        raw = pd.DataFrame(new_trials)
    summary = _summarize(raw)
    summary_path = results_dir / "endpoint_summary.csv"
    raw.to_csv(raw_path, index=False)
    summary.to_csv(summary_path, index=False)
    return raw_path, summary_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument(
        "--initial-write-only",
        action="store_true",
        help="append/replace initial-write trials without rerunning repairs",
    )
    args = parser.parse_args()
    results = Path(__file__).resolve().parent / "results"
    if args.initial_write_only:
        run_initial_writes(results, args.repetitions)
    else:
        run(results, args.repetitions)
