"""Experiments added for the second revision round.

Four groups, one per review request:

* ``sensitivity``       -- how K(n, S) and S* move when w, RTT, V or S_B change
                           (Reviewer 1 comment 5, Reviewer 2 comment 8).
* ``storage_tradeoff``  -- storage amplification against per-event repair
                           traffic while k sweeps [k_min, k_sec], with the k
                           chosen by Eq. (8) marked (Reviewer 2 comment 3).
* ``churn_scaling``     -- repeated membership events with replacement joins,
                           varying chain length B, node count n and the number
                           of concurrent failures (Reviewer 1 comment 7,
                           Reviewer 2 comment 4).
* ``byzantine_churn``   -- retrieval success against Byzantine fraction when
                           nodes have already departed, i.e. the 3f+1 margin is
                           computed on the surviving set (Reviewer 1 comments 3
                           and 9).

Every run is seeded; the module writes raw and summary CSVs into ``results``.
"""

from __future__ import annotations

import json
import math
import random
import statistics
from pathlib import Path

from model import (
    MIB,
    Calibration,
    FullReencodeStorage,
    K_BANDWIDTH_B_S,
    K_COST_A,
    K_COST_B,
    K_RTT_S,
    TreeRepairStorage,
    adaptive_k,
    bft_fault_bound,
    bft_store_k,
    dynamic_ec_k,
    k_opt_real,
    k_security_bound,
    make_node_links,
)

RESULTS = Path(__file__).resolve().parent / "results"
RESULTS.mkdir(exist_ok=True)


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        raise ValueError(f"no rows for {path.name}")
    keys: list[str] = []
    for row in rows:
        for key in row:
            if key not in keys:
                keys.append(key)
    lines = [",".join(keys)]
    for row in rows:
        cells = []
        for key in keys:
            value = row.get(key, "")
            if isinstance(value, float):
                cells.append("" if math.isnan(value) else f"{value:.6g}")
            elif isinstance(value, bool):
                cells.append(str(int(value)))
            else:
                cells.append(str(value))
        lines.append(",".join(cells))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def load_calibration() -> Calibration:
    payload = json.loads((RESULTS / "calibration.json").read_text(encoding="utf-8"))
    return Calibration(
        encode_mib_s=float(payload["encode_mib_s_median"]),
        decode_mib_s=float(payload["decode_mib_s_median"]),
        fingerprint_mib_s=float(payload["fingerprint_mib_s_median"]),
    )


def crossover_mib(
    node_count: int,
    *,
    pipeline_width: float,
    rtt_s: float,
    bandwidth_b_s: float,
) -> float:
    """Block size S* (MiB) at which kappa(n, S) meets k_sec(n)."""
    target = float(k_security_bound(node_count))
    kwargs = dict(
        pipeline_width=pipeline_width,
        rtt_s=rtt_s,
        bandwidth_b_s=bandwidth_b_s,
    )
    # kappa grows with S: below S* the integer optimum binds, above it k = k_sec.
    if k_opt_real(node_count, 1e-6 * MIB, **kwargs) >= target:
        return 0.0
    if k_opt_real(node_count, 1e7 * MIB, **kwargs) < target:
        return math.inf
    lo, hi = 1e-6, 1e7
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if k_opt_real(node_count, mid * MIB, **kwargs) < target:
            lo = mid
        else:
            hi = mid
    return math.sqrt(lo * hi)


def sensitivity() -> list[dict[str, object]]:
    axes: list[tuple[str, list[float]]] = [
        ("baseline", [0.0]),
        ("w", [1.0, 2.0, 4.0, 8.0]),
        ("rtt_ms", [10.0, 50.0, 100.0, 200.0]),
        ("v_mbps", [100.0, 1000.0, 10000.0]),
    ]
    rows: list[dict[str, object]] = []
    for node_count in (10, 50, 100):
        for block_mib in (1.0, 5.0, 20.0, 100.0):
            for axis, values in axes:
                for value in values:
                    width = value if axis == "w" else 1.0
                    rtt = value / 1000.0 if axis == "rtt_ms" else K_RTT_S
                    bandwidth = (
                        value * 1e6 / 8 if axis == "v_mbps" else K_BANDWIDTH_B_S
                    )
                    kwargs = dict(
                        pipeline_width=width,
                        rtt_s=rtt,
                        bandwidth_b_s=bandwidth,
                    )
                    k = adaptive_k(
                        node_count, int(block_mib * MIB), **kwargs
                    )
                    kappa = k_opt_real(
                        node_count, int(block_mib * MIB), **kwargs
                    )
                    rows.append(
                        {
                            "axis": axis,
                            "axis_value": value,
                            "node_count": node_count,
                            "block_mib": block_mib,
                            "k": k,
                            "k_sec": k_security_bound(node_count),
                            "kappa": kappa,
                            "s_star_mib": crossover_mib(
                                node_count,
                                pipeline_width=width,
                                rtt_s=rtt,
                                bandwidth_b_s=bandwidth,
                            ),
                        }
                    )
    write_csv(RESULTS / "sensitivity_raw.csv", rows)

    summaries: list[dict[str, object]] = []
    for node_count in (10, 50, 100):
        for block_mib in (1.0, 5.0, 20.0, 100.0):
            base = next(
                row
                for row in rows
                if row["axis"] == "baseline"
                and row["node_count"] == node_count
                and row["block_mib"] == block_mib
            )
            for axis in ("w", "rtt_ms", "v_mbps"):
                for row in rows:
                    if (
                        row["axis"] != axis
                        or row["node_count"] != node_count
                        or row["block_mib"] != block_mib
                    ):
                        continue
                    summaries.append(
                        {
                            **row,
                            "k_at_baseline": base["k"],
                            "regime": (
                                "k = k_opt < k_sec"
                                if row["k"] < row["k_sec"]
                                else "k = k_sec (bound active)"
                            ),
                        }
                    )
    write_csv(RESULTS / "sensitivity_summary.csv", summaries)
    return rows


def storage_tradeoff() -> list[dict[str, object]]:
    node_count = 50
    block_mib = 100.0
    block_bytes = int(block_mib * MIB)
    k_sec = k_security_bound(node_count)
    chosen = adaptive_k(node_count, block_bytes)
    rows: list[dict[str, object]] = []
    for k in range(2, k_sec + 1):
        shard = math.ceil(block_bytes / k)
        leaving = node_count - 1
        child_k = min(k_security_bound(leaving), adaptive_k(leaving, shard))
        child_parity = leaving - child_k
        repair_leave = (1 + child_parity) * shard
        repair_fail = (k + child_parity) * shard
        storage_mib = node_count * shard / MIB
        cost = K_COST_A * node_count * block_mib / k + K_COST_B * 1.5 * (k - 1) * (
            K_RTT_S + block_bytes / (K_BANDWIDTH_B_S * k)
        )
        rows.append(
            {
                "node_count": node_count,
                "block_mib": block_mib,
                "k": k,
                "parity": node_count - k,
                "margin_fraction": (node_count - k) / node_count,
                "shard_kib": shard / 1024.0,
                "storage_amp": storage_mib / block_mib,
                "repair_leave_mib": repair_leave / MIB,
                "repair_fail_mib": repair_fail / MIB,
                "expected_cost": cost,
                "selected": k == chosen,
                "k_sec": k_sec,
            }
        )
    min_cost = min(row["expected_cost"] for row in rows)
    for row in rows:
        row["cost_over_min"] = row["expected_cost"] / min_cost
    write_csv(RESULTS / "storage_tradeoff.csv", rows)
    return rows


def _churn_grid() -> list[tuple[str, int, int]]:
    grid = [("chain_length", block_count, 32) for block_count in (16, 64, 256)]
    grid += [("node_count", 64, node_count) for node_count in (16, 32, 64)]
    return grid


def churn_scaling(calibration: Calibration, seeds: int = 10) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for sweep, block_count, node_count in _churn_grid():
        for mode in ("graceful", "abrupt"):
            for concurrency in (1, 2, 4):
                for seed in range(seeds):
                    links = make_node_links(node_count + 8 * concurrency, seed=910_000 + seed)
                    common = {
                        "node_count": node_count,
                        "block_count": block_count,
                        "block_size_bytes": MIB,
                        "links": links,
                        "calibration": calibration,
                    }
                    tree = TreeRepairStorage(**common, depth_limit=4)
                    full = FullReencodeStorage(
                        **common, method="BFT-Store", k_policy=bft_store_k
                    )
                    rng = random.Random(920_000 + seed)
                    tree_bytes = full_bytes = 0
                    tree_s = full_s = 0.0
                    next_id = node_count
                    full_next = 10_000
                    for event in range(8):
                        victims = rng.sample(sorted(tree.active_nodes), concurrency)
                        for node in victims:
                            result = tree.exit_node(
                                node,
                                graceful=(mode == "graceful"),
                                rng=rng,
                            )
                            tree_bytes += result.network_bytes
                            tree_s += result.latency_s
                        joined = []
                        for _ in victims:
                            tree.join_node(next_id, rng=rng)
                            joined.append(next_id)
                            next_id += 1
                        for node in victims:
                            result = full.exit_node(node)
                            full_bytes += result.network_bytes
                            full_s += result.latency_s
                        for node in joined:
                            links[node] = links[min(tree.active_nodes)]
                            full.active_nodes.add(node)
                        # The baseline must encode over the node set it reports:
                        # k is chosen for the current width, not for the width
                        # left behind by the departing nodes.
                        full.k = min(
                            len(full.active_nodes),
                            full.k_policy(len(full.active_nodes)),
                        )
                        rows.append(
                            {
                                "sweep": sweep,
                                "seed": seed,
                                "mode": mode,
                                "concurrency": concurrency,
                                "event": event + 1,
                                "block_count": block_count,
                                "node_count": node_count,
                                "active_nodes": len(tree.active_nodes),
                                "tree_bytes": tree_bytes,
                                "tree_latency_s": tree_s,
                                "full_bytes": full_bytes,
                                "full_latency_s": full_s,
                                "tree_depth": tree.max_depth,
                                "tree_storage_mib": tree.storage_bytes / MIB,
                                "full_storage_mib": full.storage_bytes / MIB,
                                "logical_mib": block_count,
                                "bytes_saved": 1.0 - tree_bytes / full_bytes,
                                "latency_saved": 1.0 - tree_s / full_s,
                            }
                        )
    write_csv(RESULTS / "churn_scaling_raw.csv", rows)

    summaries: list[dict[str, object]] = []
    groups: dict[tuple[object, ...], list[dict[str, object]]] = {}
    for row in rows:
        key = (
            row["sweep"],
            row["mode"],
            row["concurrency"],
            row["block_count"],
            row["node_count"],
            row["event"],
        )
        groups.setdefault(key, []).append(row)
    for key, group in sorted(groups.items(), key=lambda item: str(item[0])):
        sweep, mode, concurrency, block_count, node_count, event = key
        for metric in (
            "tree_bytes",
            "tree_latency_s",
            "full_bytes",
            "full_latency_s",
            "tree_depth",
            "tree_storage_mib",
            "full_storage_mib",
            "bytes_saved",
            "latency_saved",
        ):
            values = [float(row[metric]) for row in group]
            summaries.append(
                {
                    "sweep": sweep,
                    "mode": mode,
                    "concurrency": concurrency,
                    "block_count": block_count,
                    "node_count": node_count,
                    "event": event,
                    "metric": metric,
                    "mean": statistics.fmean(values),
                    "stdev": statistics.stdev(values) if len(values) > 1 else 0.0,
                    "n": len(values),
                }
            )
    write_csv(RESULTS / "churn_scaling_summary.csv", summaries)
    return rows


def byzantine_churn(seeds: int = 10) -> list[dict[str, object]]:
    node_count = 32
    schemes = {
        "Adaptive-EC tree + fingerprint": None,
        "BFT-Store": bft_store_k,
        "Dynamic-EC (middle risk)": lambda n: dynamic_ec_k(n, "middle"),
        "Sia (10/30)": lambda n: 10,
        "Storj (29/80)": lambda n: min(n - 1, 29),
    }
    rows: list[dict[str, object]] = []
    for seed in range(seeds):
        rng = random.Random(930_000 + seed)
        departed: list[int] = []
        remaining = list(range(node_count))
        for step in (0, 2, 4):
            while len(departed) < step:
                departed.append(remaining.pop(rng.randrange(len(remaining))))
            active = list(remaining)
            for corrupt_count in range(0, min(len(active) - 1, 15) + 1):
                corrupt = set(rng.sample(active, corrupt_count))
                consensus_safe = 3 * corrupt_count < len(active)
                for method, policy in schemes.items():
                    if policy is None:
                        success = consensus_safe
                    else:
                        k = min(len(active), policy(len(active)))
                        honest = [node for node in active if node not in corrupt]
                        success = len(honest) >= k and consensus_safe
                    rows.append(
                        {
                            "seed": seed,
                            "churn_events": step,
                            "active_nodes": len(active),
                            "corrupt_nodes": corrupt_count,
                            "corrupt_fraction_initial": corrupt_count / node_count,
                            "corrupt_fraction_active": corrupt_count / len(active),
                            "method": method,
                            "success": success,
                            "consensus_safe": consensus_safe,
                        }
                    )
    write_csv(RESULTS / "byzantine_churn_raw.csv", rows)

    groups: dict[tuple[object, ...], list[dict[str, object]]] = {}
    for row in rows:
        key = (
            row["method"],
            row["churn_events"],
            row["corrupt_nodes"],
            row["active_nodes"],
        )
        groups.setdefault(key, []).append(row)
    summaries: list[dict[str, object]] = []
    for key, group in sorted(groups.items(), key=lambda item: str(item[0])):
        method, churn, corrupt, active = key
        values = [float(bool(row["success"])) for row in group]
        summaries.append(
            {
                "method": method,
                "churn_events": churn,
                "active_nodes": active,
                "corrupt_nodes": corrupt,
                "corrupt_fraction_initial": corrupt / node_count,
                "corrupt_fraction_active": corrupt / active,
                "success_rate": statistics.fmean(values),
                "n": len(values),
            }
        )
    write_csv(RESULTS / "byzantine_churn_summary.csv", summaries)
    return rows


def main() -> None:
    calibration = load_calibration()
    sensitivity()
    storage_tradeoff()
    churn_scaling(calibration)
    byzantine_churn()


if __name__ == "__main__":
    main()
