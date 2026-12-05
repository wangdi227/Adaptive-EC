"""Run fair, seeded churn comparisons using one shared event model."""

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
    bft_store_k,
    dynamic_ec_k,
    make_node_links,
)


NODE_COUNT = 16
BLOCK_COUNT = 16
BLOCK_SIZE_BYTES = 1 * MIB
EXIT_STEPS = 8
SEEDS = tuple(range(30))
RETRIEVAL_REPETITIONS = 20


def load_calibration(results_dir: Path) -> Calibration:
    with (results_dir / "calibration.json").open(encoding="utf-8") as handle:
        data = json.load(handle)
    return Calibration(
        encode_mib_s=float(data["encode_mib_s_median"]),
        decode_mib_s=float(data["decode_mib_s_median"]),
        fingerprint_mib_s=float(data["fingerprint_mib_s_median"]),
    )


def _retrieval_metrics(storage, rng: random.Random) -> dict[str, float]:
    costs = []
    for _ in range(RETRIEVAL_REPETITIONS):
        if isinstance(storage, TreeRepairStorage):
            costs.append(storage.retrieve_ledger(rng=rng))
        else:
            costs.append(storage.retrieve_ledger())
    successful = [cost for cost in costs if cost.success]
    success_rate = len(successful) / len(costs)
    return {
        "read_success_rate": success_rate,
        "read_latency_p50_ms": (
            float(np.median([cost.latency_s for cost in successful]) * 1000)
            if successful
            else math.nan
        ),
        "read_latency_p95_ms": (
            float(np.percentile([cost.latency_s for cost in successful], 95) * 1000)
            if successful
            else math.nan
        ),
        "read_network_bytes_mean": (
            float(np.mean([cost.network_bytes for cost in costs]))
            if costs
            else math.nan
        ),
    }


def _make_methods(
    links,
    calibration: Calibration,
) -> list[tuple[str, object]]:
    common = {
        "node_count": NODE_COUNT,
        "block_count": BLOCK_COUNT,
        "block_size_bytes": BLOCK_SIZE_BYTES,
        "links": links,
        "calibration": calibration,
    }
    return [
        (
            "Adaptive-EC tree (unbounded)",
            TreeRepairStorage(**common, depth_limit=None),
        ),
        (
            "Adaptive-EC tree (Dmax=2)",
            TreeRepairStorage(**common, depth_limit=2),
        ),
        (
            "BFT-Store-style full re-encode",
            FullReencodeStorage(
                **common,
                method="BFT-Store-style full re-encode",
                k_policy=bft_store_k,
            ),
        ),
        (
            "Dynamic-EC (low risk)",
            FullReencodeStorage(
                **common,
                method="Dynamic-EC (low risk)",
                k_policy=lambda n: dynamic_ec_k(n, "low"),
            ),
        ),
        (
            "Dynamic-EC (middle risk)",
            FullReencodeStorage(
                **common,
                method="Dynamic-EC (middle risk)",
                k_policy=lambda n: dynamic_ec_k(n, "middle"),
            ),
        ),
        (
            "Dynamic-EC (high risk)",
            FullReencodeStorage(
                **common,
                method="Dynamic-EC (high risk)",
                k_policy=lambda n: dynamic_ec_k(n, "high"),
            ),
        ),
    ]


def run_churn(results_dir: Path, calibration: Calibration) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    logical_bytes = BLOCK_COUNT * BLOCK_SIZE_BYTES
    for failure_mode in ("graceful", "abrupt"):
        for seed in SEEDS:
            trace_rng = random.Random(10_000 + seed)
            exit_order = list(range(NODE_COUNT))
            trace_rng.shuffle(exit_order)
            links = make_node_links(NODE_COUNT, seed=20_000 + seed)
            for method, storage in _make_methods(links, calibration):
                rng = random.Random(30_000 + seed)
                cumulative_repair_bytes = 0
                initial_read = _retrieval_metrics(storage, rng)
                rows.append(
                    {
                        "seed": seed,
                        "failure_mode": failure_mode,
                        "method": method,
                        "exit_step": 0,
                        "exit_fraction": 0.0,
                        "remaining_nodes": NODE_COUNT,
                        "departed_node": "",
                        "repair_success": True,
                        "repair_network_bytes_step": 0,
                        "repair_network_bytes_cumulative": 0,
                        "repair_source_bytes_step": 0,
                        "repair_latency_ms": 0.0,
                        "storage_bytes": storage.storage_bytes,
                        "storage_amplification": storage.storage_bytes / logical_bytes,
                        "max_depth": storage.max_depth,
                        "active_fragment_count": storage.active_fragment_count,
                        "compaction": False,
                        **initial_read,
                        "read_amplification": (
                            initial_read["read_network_bytes_mean"] / logical_bytes
                        ),
                    }
                )
                for step, node_id in enumerate(exit_order[:EXIT_STEPS], start=1):
                    if isinstance(storage, TreeRepairStorage):
                        repair = storage.exit_node(
                            node_id,
                            graceful=failure_mode == "graceful",
                            rng=rng,
                        )
                    else:
                        repair = storage.exit_node(node_id)
                    cumulative_repair_bytes += repair.network_bytes
                    read = _retrieval_metrics(storage, rng)
                    rows.append(
                        {
                            "seed": seed,
                            "failure_mode": failure_mode,
                            "method": method,
                            "exit_step": step,
                            "exit_fraction": step / NODE_COUNT,
                            "remaining_nodes": NODE_COUNT - step,
                            "departed_node": node_id,
                            "repair_success": repair.success,
                            "repair_network_bytes_step": repair.network_bytes,
                            "repair_network_bytes_cumulative": cumulative_repair_bytes,
                            "repair_source_bytes_step": repair.source_bytes,
                            "repair_latency_ms": repair.latency_s * 1000,
                            "storage_bytes": storage.storage_bytes,
                            "storage_amplification": storage.storage_bytes
                            / logical_bytes,
                            "max_depth": storage.max_depth,
                            "active_fragment_count": storage.active_fragment_count,
                            "compaction": repair.compaction,
                            **read,
                            "read_amplification": (
                                read["read_network_bytes_mean"] / logical_bytes
                            ),
                        }
                    )
    _write_csv(results_dir / "churn_raw.csv", rows)
    return rows


def run_byzantine(
    results_dir: Path,
    calibration: Calibration,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    # Four departures leave 12 active nodes. Sweep integer fault counts so the
    # classical n >= 3f + 1 boundary is represented exactly: f_BFT = 3.
    corrupt_counts = tuple(range(0, 7))
    for seed in SEEDS:
        links = make_node_links(NODE_COUNT, seed=40_000 + seed)
        common = {
            "node_count": NODE_COUNT,
            "block_count": BLOCK_COUNT,
            "block_size_bytes": BLOCK_SIZE_BYTES,
            "links": links,
            "calibration": calibration,
        }
        method = "Adaptive-EC tree (Dmax=2) + fingerprint"
        storage = TreeRepairStorage(**common, depth_limit=2)
        trace_rng = random.Random(50_000 + seed)
        order = list(range(NODE_COUNT))
        trace_rng.shuffle(order)
        method_rng = random.Random(50_000 + seed)
        for node_id in order[:4]:
            storage.exit_node(node_id, graceful=True, rng=method_rng)

        active = sorted(storage.active_nodes)
        for corrupt_count in corrupt_counts:
            fraction = corrupt_count / len(active)
            for repetition in range(RETRIEVAL_REPETITIONS):
                trial_rng = random.Random(
                    60_000
                    + seed * 1_000
                    + corrupt_count * 20
                    + repetition
                )
                corrupt_nodes = set(trial_rng.sample(active, corrupt_count))
                cost = storage.retrieve_ledger(
                    corrupt_nodes=corrupt_nodes,
                    rng=trial_rng,
                )
                consensus_safe = 3 * corrupt_count < len(active)
                rows.append(
                    {
                        "seed": seed,
                        "repetition": repetition,
                        "method": method,
                        "exit_step": 4,
                        "remaining_nodes": len(active),
                        "bft_bound_nodes": (len(active) - 1) // 3,
                        "corrupt_fraction": fraction,
                        "corrupt_nodes": corrupt_count,
                        "storage_success": cost.success,
                        "consensus_safe": consensus_safe,
                        "success": cost.success and consensus_safe,
                        "network_bytes": cost.network_bytes,
                        "latency_ms": cost.latency_s * 1000,
                        "verified_fragments": cost.verified_fragments,
                        "rejected_fragments": cost.rejected_fragments,
                    }
                )
    _write_csv(results_dir / "byzantine_raw.csv", rows)
    return rows


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        raise ValueError(f"refusing to write empty result set: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _mean_ci95(values: list[float]) -> tuple[float, float, float, float, int]:
    finite = np.asarray([value for value in values if math.isfinite(value)], dtype=float)
    if finite.size == 0:
        return math.nan, math.nan, math.nan, math.nan, 0
    mean = float(np.mean(finite))
    std = float(np.std(finite, ddof=1)) if finite.size > 1 else 0.0
    half = (
        NormalDist().inv_cdf(0.975) * std / math.sqrt(finite.size)
        if finite.size > 1
        else 0.0
    )
    return mean, std, mean - half, mean + half, int(finite.size)


def summarize_churn(
    results_dir: Path,
    rows: list[dict[str, object]],
) -> list[dict[str, object]]:
    metrics = (
        "repair_network_bytes_step",
        "repair_network_bytes_cumulative",
        "repair_source_bytes_step",
        "repair_latency_ms",
        "storage_bytes",
        "storage_amplification",
        "read_success_rate",
        "read_latency_p50_ms",
        "read_latency_p95_ms",
        "read_amplification",
        "max_depth",
        "active_fragment_count",
    )
    grouped: dict[tuple[object, ...], list[dict[str, object]]] = {}
    for row in rows:
        key = (
            row["failure_mode"],
            row["method"],
            row["exit_step"],
            row["exit_fraction"],
            row["remaining_nodes"],
        )
        grouped.setdefault(key, []).append(row)

    summaries: list[dict[str, object]] = []
    for key, group_rows in sorted(grouped.items(), key=lambda item: str(item[0])):
        failure_mode, method, step, fraction, remaining = key
        for metric in metrics:
            values = [float(row[metric]) for row in group_rows]
            mean, std, low, high, count = _mean_ci95(values)
            summaries.append(
                {
                    "failure_mode": failure_mode,
                    "method": method,
                    "exit_step": step,
                    "exit_fraction": fraction,
                    "remaining_nodes": remaining,
                    "metric": metric,
                    "mean": mean,
                    "std": std,
                    "ci95_low": low,
                    "ci95_high": high,
                    "n": count,
                    "repair_failure_count": sum(
                        not bool(row["repair_success"]) for row in group_rows
                    ),
                }
            )
    _write_csv(results_dir / "churn_summary.csv", summaries)
    return summaries


def summarize_byzantine(
    results_dir: Path,
    rows: list[dict[str, object]],
) -> list[dict[str, object]]:
    grouped: dict[tuple[str, float], list[dict[str, object]]] = {}
    for row in rows:
        key = (str(row["method"]), float(row["corrupt_fraction"]))
        grouped.setdefault(key, []).append(row)
    summaries: list[dict[str, object]] = []
    for (method, fraction), group_rows in sorted(grouped.items()):
        success_values = [float(bool(row["success"])) for row in group_rows]
        for metric, values in (
            ("success_rate", success_values),
            ("network_bytes", [float(row["network_bytes"]) for row in group_rows]),
            ("latency_ms", [float(row["latency_ms"]) for row in group_rows]),
            (
                "rejected_fragments",
                [float(row["rejected_fragments"]) for row in group_rows],
            ),
        ):
            mean, std, low, high, count = _mean_ci95(values)
            summaries.append(
                {
                    "method": method,
                    "corrupt_fraction": fraction,
                    "metric": metric,
                    "mean": mean,
                    "std": std,
                    "ci95_low": low,
                    "ci95_high": high,
                    "n": count,
                }
            )
    _write_csv(results_dir / "byzantine_summary.csv", summaries)
    return summaries


if __name__ == "__main__":
    output = Path(__file__).resolve().parent / "results"
    calibration_ = load_calibration(output)
    churn_ = run_churn(output, calibration_)
    summarize_churn(output, churn_)
    byzantine_ = run_byzantine(output, calibration_)
    summarize_byzantine(output, byzantine_)
