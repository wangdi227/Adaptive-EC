"""Expanded calibrated scaling and original-experiment comparisons.

The 5--100 MiB and 10--100 node sweeps are not physical deployments.  They
reuse measured local codec/fingerprint rates and seeded heterogeneous links so
that every storage policy is evaluated under the same resource model.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import random
from statistics import NormalDist

import numpy as np

from model import (
    Calibration,
    FullReencodeStorage,
    MIB,
    TreeRepairStorage,
    bft_fault_bound,
    bft_store_k,
    dynamic_ec_k,
    make_node_links,
)


BLOCK_SIZES_MIB = (5, 10, 20, 40, 60, 80, 100)
NODE_COUNTS = tuple(range(10, 101, 10))
SEEDS = tuple(range(30))
FIXED_NODE_COUNT = 100
FIXED_BLOCK_SIZE_MIB = 50
NODE_CAPACITY_GIB = 10
BYZANTINE_REPETITIONS = 100
CHURN_NODE_COUNT = 50
CHURN_BLOCK_SIZE_MIB = 100
CHURN_EXIT_STEPS = tuple(range(0, 41, 5))

METHODS = (
    "Tree-shaped Adaptive-EC",
    "Dynamic-EC (middle risk)",
    "BFT-Store",
    "Sia (10/30)",
    "Storj (29/80)",
    "Filecoin (3 replicas, no PoRep)",
)

BYZANTINE_METHODS = (
    "Tree-shaped Adaptive-EC",
    "BFT-Store",
    "Dynamic-EC (middle risk)",
    "Sia (10/30)",
    "Storj (29/80)",
    "Filecoin (reported 20% assumption)",
)


def load_calibration(results_dir: Path) -> Calibration:
    with (results_dir / "calibration.json").open(encoding="utf-8") as handle:
        data = json.load(handle)
    return Calibration(
        encode_mib_s=float(data["encode_mib_s_median"]),
        decode_mib_s=float(data["decode_mib_s_median"]),
        fingerprint_mib_s=float(data["fingerprint_mib_s_median"]),
    )


def tree_optimal_k(block_size_mib: float, node_count: int) -> int:
    """Reproduce the manuscript optimizer and its n-2f security constraint."""
    k_max = bft_store_k(node_count)
    network_bytes_s = 1e9 / 8
    block_bytes = block_size_mib * MIB
    best_k = 1
    best_cost = math.inf
    for k in range(1, k_max + 1):
        storage_cost = 0.5 * node_count * block_size_mib / k
        latency_cost = 0.5 * 1.5 * (k - 1) * (
            0.1 + block_bytes / (network_bytes_s * k)
        )
        cost = storage_cost + latency_cost
        if cost < best_cost:
            best_cost = cost
            best_k = k
    return best_k


def method_geometry(
    method: str,
    block_size_mib: float,
    node_count: int,
) -> tuple[int | None, int]:
    if method == "Tree-shaped Adaptive-EC":
        return tree_optimal_k(block_size_mib, node_count), node_count
    if method == "Dynamic-EC (middle risk)":
        return dynamic_ec_k(node_count, "middle"), node_count
    if method == "BFT-Store":
        return bft_store_k(node_count), node_count
    if method.startswith("Sia"):
        return 10, 30
    if method.startswith("Storj"):
        return 29, 80
    return None, 3


def _link_medians(node_count: int, seed: int) -> tuple[float, float, float]:
    links = make_node_links(node_count, seed=700_000 + seed)
    upload = float(np.median([link.upload_bytes_s for link in links.values()]))
    download = float(
        np.median([link.download_bytes_s for link in links.values()])
    )
    rtt = float(np.median([link.rtt_s for link in links.values()]))
    return upload, download, rtt


def _metrics(
    method: str,
    block_size_mib: float,
    node_count: int,
    calibration: Calibration,
    seed: int,
) -> dict[str, float | int]:
    block_bytes = block_size_mib * MIB
    k, stored_fragments = method_geometry(method, block_size_mib, node_count)
    upload, download, rtt = _link_medians(node_count, seed)

    if k is None:
        shard_bytes = block_bytes
        stored_bytes = stored_fragments * block_bytes
        write_s = (
            block_bytes / calibration.fingerprint_bytes_s
            + shard_bytes / upload
            + rtt
        )
        read_s = (
            block_bytes / calibration.fingerprint_bytes_s
            + block_bytes / download
            + rtt
        )
        repair_s = (
            block_bytes / download
            + block_bytes / upload
            + 2 * block_bytes / calibration.fingerprint_bytes_s
            + 2 * rtt
        )
        data_fragments = 1
    else:
        shard_bytes = math.ceil(block_bytes / k)
        stored_bytes = stored_fragments * shard_bytes
        integrity_s = stored_bytes / calibration.fingerprint_bytes_s
        encode_s = block_bytes / calibration.encode_bytes_s
        # Placement is parallel; the critical path is one shard plus local CPU.
        write_s = encode_s + integrity_s + shard_bytes / upload + rtt
        read_parallel_rounds = max(1, math.ceil(k / 32))
        read_s = (
            block_bytes / calibration.fingerprint_bytes_s
            + block_bytes / calibration.decode_bytes_s
            + shard_bytes / download
            + read_parallel_rounds * rtt
        )
        data_fragments = k

        if method == "Tree-shaped Adaptive-EC":
            child_n = max(1, node_count - 1)
            child_k = tree_optimal_k(shard_bytes / MIB, child_n)
            child_shard = math.ceil(shard_bytes / child_k)
            child_stored = child_n * child_shard
            repair_s = (
                shard_bytes / calibration.fingerprint_bytes_s
                + shard_bytes / calibration.encode_bytes_s
                + child_stored / calibration.fingerprint_bytes_s
                + child_shard / upload
                + rtt
            )
        elif method in ("Dynamic-EC (middle risk)", "BFT-Store"):
            repaired_n = max(1, node_count - 1)
            repaired_k = (
                dynamic_ec_k(repaired_n, "middle")
                if method.startswith("Dynamic")
                else bft_store_k(repaired_n)
            )
            repaired_shard = math.ceil(block_bytes / repaired_k)
            repaired_stored = repaired_n * repaired_shard
            repair_s = (
                read_s
                + block_bytes / calibration.encode_bytes_s
                + repaired_stored / calibration.fingerprint_bytes_s
                + repaired_shard / upload
                + rtt
            )
        else:
            repair_s = (
                read_s
                + block_bytes / calibration.encode_bytes_s
                + shard_bytes / calibration.fingerprint_bytes_s
                + shard_bytes / upload
                + rtt
            )

    raw_capacity = node_count * NODE_CAPACITY_GIB * 1024**3
    return {
        "data_fragments": data_fragments,
        "stored_fragments": stored_fragments,
        "storage_bytes": int(stored_bytes),
        "storage_amplification": stored_bytes / block_bytes,
        "storage_capacity_blocks": math.floor(raw_capacity / stored_bytes),
        "write_latency_ms": write_s * 1000,
        "read_latency_ms": read_s * 1000,
        "repair_latency_ms": repair_s * 1000,
        "write_throughput_mib_s": block_size_mib / write_s,
        "read_throughput_mib_s": block_size_mib / read_s,
    }


def run_scaling(
    results_dir: Path,
    calibration: Calibration,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    sweeps = [
        (
            "block_size",
            ((block_size, FIXED_NODE_COUNT) for block_size in BLOCK_SIZES_MIB),
        ),
        (
            "node_count",
            ((FIXED_BLOCK_SIZE_MIB, node_count) for node_count in NODE_COUNTS),
        ),
    ]
    for sweep, points in sweeps:
        for block_size_mib, node_count in points:
            for seed in SEEDS:
                for method in METHODS:
                    rows.append(
                        {
                            "sweep": sweep,
                            "seed": seed,
                            "method": method,
                            "block_size_mib": block_size_mib,
                            "node_count": node_count,
                            **_metrics(
                                method,
                                block_size_mib,
                                node_count,
                                calibration,
                                seed,
                            ),
                            "model_type": (
                                "calibrated scaling model using measured local "
                                "codec/fingerprint rates and seeded 1-Gbps links"
                            ),
                        }
                    )
    _write_csv(results_dir / "scaling_raw.csv", rows)
    return rows


def run_original_byzantine(results_dir: Path) -> list[dict[str, object]]:
    """Reproduce the original comparison under explicit published assumptions."""
    node_count = 100
    fault_counts = (0, 5, 10, 15, 20, 25, 30, 33, 34, 40, 50)
    rows: list[dict[str, object]] = []
    for seed in SEEDS:
        for corrupt_count in fault_counts:
            for repetition in range(BYZANTINE_REPETITIONS):
                for method in BYZANTINE_METHODS:
                    rng = random.Random(
                        800_000
                        + seed * 100_000
                        + corrupt_count * 1_000
                        + repetition * 10
                        + BYZANTINE_METHODS.index(method)
                    )
                    if method in (
                        "Tree-shaped Adaptive-EC",
                        "BFT-Store",
                        "Dynamic-EC (middle risk)",
                    ):
                        # The commit threshold, not the parity budget, sets the
                        # step: Dynamic-EC keeps 5f/3 parity rows, which buys
                        # storage efficiency but does not move n >= 3f + 1.
                        success = 3 * corrupt_count < node_count
                        basis = "strict n >= 3f + 1 BFT condition"
                    elif method.startswith("Sia"):
                        chosen = rng.sample(range(node_count), 10)
                        success = all(node >= corrupt_count for node in chosen)
                        basis = "all k=10 initially selected shards must be honest"
                    elif method.startswith("Storj"):
                        chosen = rng.sample(range(node_count), 29)
                        success = all(node >= corrupt_count for node in chosen)
                        basis = "all k=29 initially selected shards must be honest"
                    else:
                        success = corrupt_count < 20
                        basis = "20% cutoff stated in the original manuscript"
                    rows.append(
                        {
                            "seed": seed,
                            "repetition": repetition,
                            "method": method,
                            "node_count": node_count,
                            "corrupt_nodes": corrupt_count,
                            "corrupt_fraction": corrupt_count / node_count,
                            "success": success,
                            "comparison_basis": basis,
                        }
                    )
    _write_csv(results_dir / "byzantine_systems_raw.csv", rows)
    return rows


def _membership_storage(
    method: str,
    calibration: Calibration,
    seed: int,
) -> TreeRepairStorage | FullReencodeStorage:
    links = make_node_links(CHURN_NODE_COUNT, seed=900_000 + seed)
    common = {
        "node_count": CHURN_NODE_COUNT,
        "block_count": 1,
        "block_size_bytes": CHURN_BLOCK_SIZE_MIB * MIB,
        "links": links,
        "calibration": calibration,
    }
    if method == "Tree-shaped Adaptive-EC":
        return TreeRepairStorage(**common, depth_limit=2)
    if method == "Dynamic-EC (middle risk)":
        return FullReencodeStorage(
            **common,
            method=method,
            k_policy=lambda n: dynamic_ec_k(n, "middle"),
        )
    return FullReencodeStorage(
        **common,
        method=method,
        k_policy=bft_store_k,
    )


def run_original_churn(
    results_dir: Path,
    calibration: Calibration,
) -> list[dict[str, object]]:
    """Retain the manuscript's n=50, 100-MiB continuous-exit experiment.

    The three permissioned-membership methods execute the calibrated storage
    model.  The DSN lines retain the original manuscript's stated availability
    cutoffs and are labelled contextual assumptions rather than deployments.
    """
    rows: list[dict[str, object]] = []
    membership_methods = METHODS[:3]
    for seed in SEEDS:
        exit_order = list(range(CHURN_NODE_COUNT))
        random.Random(910_000 + seed).shuffle(exit_order)
        for method in membership_methods:
            storage = _membership_storage(method, calibration, seed)
            interval_latencies: list[float] = []
            repair_success = True
            for exit_count in range(0, max(CHURN_EXIT_STEPS) + 1):
                if exit_count > 0:
                    node_id = exit_order[exit_count - 1]
                    if isinstance(storage, TreeRepairStorage):
                        repair = storage.exit_node(
                            node_id,
                            graceful=True,
                            rng=random.Random(
                                920_000 + seed * 1_000 + exit_count
                            ),
                        )
                    else:
                        repair = storage.exit_node(node_id)
                    repair_success = repair_success and repair.success
                    interval_latencies.append(repair.latency_s * 1000)
                if exit_count not in CHURN_EXIT_STEPS:
                    continue
                read = storage.retrieve_ledger()
                rows.append(
                    {
                        "seed": seed,
                        "method": method,
                        "initial_node_count": CHURN_NODE_COUNT,
                        "active_nodes": CHURN_NODE_COUNT - exit_count,
                        "exit_count": exit_count,
                        "exit_fraction": exit_count / CHURN_NODE_COUNT,
                        "block_size_mib": CHURN_BLOCK_SIZE_MIB,
                        "storage_bytes": storage.storage_bytes,
                        "repair_latency_ms": (
                            float(np.mean(interval_latencies[-5:]))
                            if interval_latencies
                            else 0.0
                        ),
                        "read_latency_ms": read.latency_s * 1000,
                        "repair_success": repair_success,
                        "read_success": read.success,
                        "comparison_basis": (
                            "calibrated permanent-membership contraction"
                        ),
                    }
                )

        for method in METHODS[3:]:
            base = _metrics(
                method,
                CHURN_BLOCK_SIZE_MIB,
                CHURN_NODE_COUNT,
                calibration,
                seed,
            )
            for exit_count in CHURN_EXIT_STEPS:
                fraction = exit_count / CHURN_NODE_COUNT
                if method.startswith("Sia"):
                    repair_success = fraction < 0.40
                    read_success = fraction < 0.65
                    cutoff = "40% repair and 65% read cutoffs from manuscript"
                elif method.startswith("Storj"):
                    repair_success = fraction < 0.20
                    read_success = fraction < 0.20
                    cutoff = "20% failure cutoff from manuscript"
                else:
                    repair_success = True
                    read_success = True
                    cutoff = (
                        "optimistic three-replica replacement; PoRep omitted"
                    )
                contention = 1.0 / max(0.2, 1.0 - fraction)
                rows.append(
                    {
                        "seed": seed,
                        "method": method,
                        "initial_node_count": CHURN_NODE_COUNT,
                        "active_nodes": CHURN_NODE_COUNT - exit_count,
                        "exit_count": exit_count,
                        "exit_fraction": fraction,
                        "block_size_mib": CHURN_BLOCK_SIZE_MIB,
                        "storage_bytes": (
                            float(base["storage_bytes"]) * (1.0 - fraction)
                        ),
                        "repair_latency_ms": (
                            float(base["repair_latency_ms"]) * contention
                            if repair_success
                            else math.nan
                        ),
                        "read_latency_ms": (
                            float(base["read_latency_ms"]) * contention
                            if read_success
                            else math.nan
                        ),
                        "repair_success": repair_success,
                        "read_success": read_success,
                        "comparison_basis": cutoff,
                    }
                )
    _write_csv(results_dir / "original_churn_raw.csv", rows)
    return rows


def _mean_ci95(values: list[float]) -> tuple[float, float, float, float, int]:
    array = np.asarray(values, dtype=float)
    array = array[np.isfinite(array)]
    if array.size == 0:
        return math.nan, math.nan, math.nan, math.nan, 0
    mean = float(array.mean())
    std = float(array.std(ddof=1)) if array.size > 1 else 0.0
    half = (
        NormalDist().inv_cdf(0.975) * std / math.sqrt(array.size)
        if array.size > 1
        else 0.0
    )
    return mean, std, mean - half, mean + half, int(array.size)


def summarize_scaling(
    results_dir: Path,
    rows: list[dict[str, object]],
) -> list[dict[str, object]]:
    metrics = (
        "data_fragments",
        "stored_fragments",
        "storage_bytes",
        "storage_amplification",
        "storage_capacity_blocks",
        "write_latency_ms",
        "read_latency_ms",
        "repair_latency_ms",
        "write_throughput_mib_s",
        "read_throughput_mib_s",
    )
    groups: dict[tuple[object, ...], list[dict[str, object]]] = {}
    for row in rows:
        key = (
            row["sweep"],
            row["method"],
            row["block_size_mib"],
            row["node_count"],
        )
        groups.setdefault(key, []).append(row)
    summaries: list[dict[str, object]] = []
    for key, group in sorted(groups.items(), key=lambda item: str(item[0])):
        sweep, method, block_size_mib, node_count = key
        for metric in metrics:
            mean, std, low, high, count = _mean_ci95(
                [float(row[metric]) for row in group]
            )
            summaries.append(
                {
                    "sweep": sweep,
                    "method": method,
                    "block_size_mib": block_size_mib,
                    "node_count": node_count,
                    "metric": metric,
                    "mean": mean,
                    "std": std,
                    "ci95_low": low,
                    "ci95_high": high,
                    "n": count,
                }
            )
    _write_csv(results_dir / "scaling_summary.csv", summaries)
    return summaries


def summarize_original_byzantine(
    results_dir: Path,
    rows: list[dict[str, object]],
) -> list[dict[str, object]]:
    groups: dict[tuple[str, int, float], list[dict[str, object]]] = {}
    for row in rows:
        key = (
            str(row["method"]),
            int(row["corrupt_nodes"]),
            float(row["corrupt_fraction"]),
        )
        groups.setdefault(key, []).append(row)
    summaries: list[dict[str, object]] = []
    for (method, corrupt_nodes, fraction), group in sorted(groups.items()):
        mean, std, low, high, count = _mean_ci95(
            [float(bool(row["success"])) for row in group]
        )
        summaries.append(
            {
                "method": method,
                "corrupt_nodes": corrupt_nodes,
                "corrupt_fraction": fraction,
                "metric": "success_rate",
                "mean": mean,
                "std": std,
                "ci95_low": low,
                "ci95_high": high,
                "n": count,
            }
        )
    _write_csv(results_dir / "byzantine_systems_summary.csv", summaries)
    return summaries


def summarize_original_churn(
    results_dir: Path,
    rows: list[dict[str, object]],
) -> list[dict[str, object]]:
    metrics = (
        "storage_bytes",
        "repair_latency_ms",
        "read_latency_ms",
        "repair_success",
        "read_success",
    )
    groups: dict[tuple[str, int, float], list[dict[str, object]]] = {}
    for row in rows:
        key = (
            str(row["method"]),
            int(row["exit_count"]),
            float(row["exit_fraction"]),
        )
        groups.setdefault(key, []).append(row)
    summaries: list[dict[str, object]] = []
    for (method, exit_count, fraction), group in sorted(groups.items()):
        for metric in metrics:
            mean, std, low, high, count = _mean_ci95(
                [float(row[metric]) for row in group]
            )
            summaries.append(
                {
                    "method": method,
                    "exit_count": exit_count,
                    "exit_fraction": fraction,
                    "metric": metric,
                    "mean": mean,
                    "std": std,
                    "ci95_low": low,
                    "ci95_high": high,
                    "n": count,
                }
            )
    _write_csv(results_dir / "original_churn_summary.csv", summaries)
    return summaries


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        raise ValueError(f"refusing to write empty result set: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(results_dir: Path) -> None:
    calibration = load_calibration(results_dir)
    scaling = run_scaling(results_dir, calibration)
    summarize_scaling(results_dir, scaling)
    byzantine = run_original_byzantine(results_dir)
    summarize_original_byzantine(results_dir, byzantine)
    churn = run_original_churn(results_dir, calibration)
    summarize_original_churn(results_dir, churn)


if __name__ == "__main__":
    run(Path(__file__).resolve().parent / "results")
