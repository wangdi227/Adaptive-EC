"""Read-path Byzantine experiments: within-group sweep, churn sweep, crash mix.

All runs use the same seeded event model as run_experiments.py, so the numbers
are comparable with the existing byzantine_raw.csv.
"""

from __future__ import annotations

import csv
import random
import sys
from pathlib import Path

from model import Calibration, MIB, TreeRepairStorage, make_node_links

BASE = Path(__file__).parent
RESULTS = BASE / "results"
OUT = RESULTS

NODE_COUNT = 16
BLOCK_COUNT = 16
BLOCK_SIZE_BYTES = 1 * MIB
REPS = 20


def load_calibration() -> Calibration:
    import json

    data = json.loads((RESULTS / "calibration.json").read_text(encoding="utf-8"))
    return Calibration(
        encode_mib_s=float(data["encode_mib_s_median"]),
        decode_mib_s=float(data["decode_mib_s_median"]),
        fingerprint_mib_s=float(data["fingerprint_mib_s_median"]),
    )


def build(seed: int, cal: Calibration) -> TreeRepairStorage:
    links = make_node_links(NODE_COUNT, seed=40_000 + seed)
    return TreeRepairStorage(
        node_count=NODE_COUNT,
        block_count=BLOCK_COUNT,
        block_size_bytes=BLOCK_SIZE_BYTES,
        links=links,
        calibration=cal,
        depth_limit=2,
    )


def write(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def sweep_after_exit(seeds, exits: int, corrupt_max: int, label: str, graceful=True):
    cal = load_calibration()
    rows = []
    group_k = None
    for seed in seeds:
        storage = build(seed, cal)
        rng = random.Random(50_000 + seed)
        order = list(range(1, NODE_COUNT))
        rng.shuffle(order)
        for node_id in order[:exits]:
            storage.exit_node(node_id, graceful=graceful, rng=rng)
        active = sorted(storage.active_nodes)
        requester = 0  # the local, trusted node: never departs
        if group_k is None:
            group_k = [storage.groups[g].k for g in storage.root_group_ids]
        for corrupt_count in range(0, corrupt_max + 1):
            for rep in range(REPS):
                trial = random.Random(60_000 + seed * 1_000 + corrupt_count * 20 + rep)
                bad = set(trial.sample([n for n in active if n != requester], corrupt_count))
                cost = storage.retrieve_ledger(corrupt_nodes=bad, rng=trial)
                rows.append(
                    {
                        "label": label,
                        "seed": seed,
                        "exits": exits,
                        "active_nodes": len(active),
                        "corrupt_nodes": corrupt_count,
                        "corrupt_fraction": corrupt_count / len(active),
                        "read_success": cost.success,
                        "rejected_fragments": cost.rejected_fragments,
                        "verified_fragments": cost.verified_fragments,
                        "network_bytes": cost.network_bytes,
                        "latency_ms": cost.latency_s * 1000,
                    }
                )
    print(label, "active", len(active), "group k", group_k, "rows", len(rows))
    return rows


def crash_then_corrupt(seeds, crashes: int, corrupt_max: int):
    """Crash without repair: the node stops answering at read time.

    The read margin is consumed by the crash, so the read bound should fall one
    for one with the number of crashed nodes.
    """
    cal = load_calibration()
    rows = []
    for seed in seeds:
        storage = build(seed, cal)
        rng = random.Random(70_000 + seed)
        order = list(range(1, NODE_COUNT))
        rng.shuffle(order)
        requester = 0  # the local, trusted node: never crashes
        for node_id in order[:crashes]:
            for fragment_id in list(storage.node_fragments[node_id]):
                fragment = storage.fragments.pop(fragment_id)
                group = storage.groups[fragment.group_id]
                group.fragment_ids.remove(fragment_id)
            storage.node_fragments[node_id] = set()
            storage.active_nodes.remove(node_id)
        active = sorted(storage.active_nodes)
        for corrupt_count in range(0, corrupt_max + 1):
            for rep in range(REPS):
                trial = random.Random(80_000 + seed * 1_000 + corrupt_count * 20 + rep)
                bad = set(trial.sample([n for n in active if n != requester], corrupt_count))
                cost = storage.retrieve_ledger(corrupt_nodes=bad, rng=trial)
                rows.append(
                    {
                        "label": f"crash{crashes}",
                        "seed": seed,
                        "crashes": crashes,
                        "active_nodes": len(active),
                        "corrupt_nodes": corrupt_count,
                        "corrupt_fraction": corrupt_count / len(active),
                        "read_success": cost.success,
                        "rejected_fragments": cost.rejected_fragments,
                        "verified_fragments": cost.verified_fragments,
                        "network_bytes": cost.network_bytes,
                        "latency_ms": cost.latency_s * 1000,
                    }
                )
    print("crash", crashes, "active", len(active), "rows", len(rows))
    return rows


def main() -> None:
    seeds = tuple(range(int(sys.argv[1]) if len(sys.argv) > 1 else 30))

    rows_a = sweep_after_exit(seeds, 4, 11, "byz")
    write(OUT / "readpath_byzantine.csv", rows_a)

    rows_b = []
    for exits in (0, 2, 4):
        rows_b += sweep_after_exit(seeds, exits, NODE_COUNT - exits - 1, f"churn{exits}")
    write(OUT / "readpath_churn.csv", rows_b)

    rows_c = []
    for crashes in (1, 2, 3, 4):
        rows_c += crash_then_corrupt(seeds, crashes, 11)
    write(OUT / "readpath_crash.csv", rows_c)


if __name__ == "__main__":
    main()




