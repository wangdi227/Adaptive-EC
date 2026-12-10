"""Seeded membership-churn model shared by all evaluated storage policies."""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import random
from typing import Callable, Iterable


MIB = 1024 * 1024


def bft_fault_bound(node_count: int) -> int:
    return max(0, (node_count - 1) // 3)


# ---------------------------------------------------------------------------
# Unified dynamic-k rule (Section 3.2 of the revised manuscript).
#
#   K(n, S) = argmin_{k in [1, n - 2f(n)]}  C_A * n * S / k
#                                          + C_B * 3/2 * (k-1) * (RTT + S/(V k))
#
# The feasible set encodes the Byzantine constraint n - k >= 2 f(n); the
# objective is the discrete version of Eq. (6).  Every encoding group (the
# root block group and every tree level) is parameterised by K(n_g, S_g),
# where S_g is the size of the object encoded by that group.
# ---------------------------------------------------------------------------
K_COST_A = 0.5              # C_A: storage weight (cost units per MiB)
K_COST_B = 0.5              # C_B: network weight (cost units per second)
K_RTT_S = 0.1               # planning round-trip time
K_BANDWIDTH_B_S = 1e9 / 8   # V: 1 Gbps
K_PIPELINE_W = 8.0          # w: in-flight collection limit of the deployment


def bandwidth_limited_width(
    source_bytes: int,
    k: int,
    rtt_s: float,
    bandwidth_b_s: float,
) -> float:
    """Largest number of shard requests the path can keep in flight.

    One shard is ``source_bytes / k``; a path holds ``V * RTT`` bytes in flight,
    so ``V * RTT / (S / k)`` requests saturate it.  Beyond that width the
    collection is bounded by the transfer itself, not by the round trip.
    """
    if k <= 1:
        return 1.0
    shard = max(1.0, source_bytes / k)
    return max(1.0, min(float(k - 1), math.ceil(bandwidth_b_s * rtt_s / shard)))


def k_security_bound(node_count: int) -> int:
    """k_sec(n) = n - 2 floor((n-1)/3); largest k that keeps 2f parity shards."""
    return max(1, node_count - 2 * bft_fault_bound(node_count))


def _k_cost(
    node_count: int,
    source_bytes: int,
    k: int,
    pipeline_width: float | None,
    rtt_s: float,
    bandwidth_b_s: float,
) -> float:
    """Expected cost of encoding at k: storage plus collection.

    The collection term charges one round trip per group of `pipeline_width`
    requests; ``None`` selects the bandwidth-limited width of Eq. (6).
    """
    storage = K_COST_A * node_count * (source_bytes / MIB) / k
    width = (
        bandwidth_limited_width(source_bytes, k, rtt_s, bandwidth_b_s)
        if pipeline_width is None
        else pipeline_width
    )
    rounds = 1.5 * (k - 1) / width
    network = K_COST_B * rounds * (rtt_s + source_bytes / (bandwidth_b_s * k))
    return storage + network


def adaptive_k(
    node_count: int,
    source_bytes: int,
    *,
    pipeline_width: float | None = K_PIPELINE_W,
    rtt_s: float = K_RTT_S,
    bandwidth_b_s: float = K_BANDWIDTH_B_S,
) -> int:
    """Return the integer optimum K(n, S) by exact enumeration over 1..k_sec."""
    if node_count <= 1:
        return 1
    k_max = k_security_bound(node_count)
    best_k = 1
    best_cost = math.inf
    for k in range(1, k_max + 1):
        cost = _k_cost(node_count, source_bytes, k, pipeline_width, rtt_s, bandwidth_b_s)
        if cost < best_cost:
            best_cost = cost
            best_k = k
    return best_k


def k_opt_real(
    node_count: int,
    source_bytes: int,
    *,
    pipeline_width: float | None = K_PIPELINE_W,
    rtt_s: float = K_RTT_S,
    bandwidth_b_s: float = K_BANDWIDTH_B_S,
) -> float:
    """Real minimiser kappa = sqrt((a-d)/c) of the cost function.

    With ``pipeline_width=None`` the width depends on k through the shard size,
    so the fixed point is taken by iteration in place of the closed form.
    """
    width = 1.0 if pipeline_width is None else pipeline_width
    kappa = math.inf
    for _ in range(16):
        a = K_COST_A * node_count * (source_bytes / MIB)
        c = K_COST_B * 1.5 * rtt_s / width
        d = K_COST_B * 1.5 * source_bytes / (bandwidth_b_s * width)
        if a <= d:
            return math.inf
        kappa = math.sqrt((a - d) / c)
        if pipeline_width is not None:
            return kappa
        new = bandwidth_limited_width(
            source_bytes, max(2, int(round(kappa))), rtt_s, bandwidth_b_s
        )
        if abs(new - width) < 1e-9:
            break
        width = new
    return kappa


def crossover_mib(
    node_count: int,
    *,
    pipeline_width: float = K_PIPELINE_W,
    rtt_s: float = K_RTT_S,
    bandwidth_b_s: float = K_BANDWIDTH_B_S,
) -> float:
    """Object size at which the continuous cost optimum reaches k_sec.

    This is the single implementation of S* used by the sensitivity sweep and
    by k_table.py.  Source sizes are reported in MiB; bandwidth remains in
    bytes/s, so the transfer term carries an explicit MiB conversion.
    """
    k_sec = k_security_bound(node_count)
    denominator = K_COST_A * node_count - (
        K_COST_B * 1.5 * MIB / (bandwidth_b_s * pipeline_width)
    )
    if denominator <= 0:
        return math.inf
    return (
        K_COST_B * 1.5 * rtt_s * k_sec * k_sec
        / (pipeline_width * denominator)
    )


def bft_store_k(node_count: int) -> int:
    return max(1, node_count - 2 * bft_fault_bound(node_count))


def dynamic_ec_k(node_count: int, risk_level: str) -> int:
    """Dynamic-EC Table 3: data fragments = n - parity fragments."""
    fault_bound = bft_fault_bound(node_count)
    if risk_level == "low":
        parity = math.ceil(4 * fault_bound / 3)
    elif risk_level == "middle":
        parity = math.ceil(5 * fault_bound / 3)
    elif risk_level == "high":
        parity = 2 * fault_bound
    else:
        raise ValueError(f"unknown Dynamic-EC risk level: {risk_level}")
    return max(1, node_count - parity)


@dataclass(frozen=True)
class Calibration:
    encode_mib_s: float
    decode_mib_s: float
    fingerprint_mib_s: float

    @property
    def encode_bytes_s(self) -> float:
        return self.encode_mib_s * MIB

    @property
    def decode_bytes_s(self) -> float:
        return self.decode_mib_s * MIB

    @property
    def fingerprint_bytes_s(self) -> float:
        return self.fingerprint_mib_s * MIB


@dataclass(frozen=True)
class NodeLink:
    upload_bytes_s: float
    download_bytes_s: float
    rtt_s: float


def make_node_links(
    node_count: int,
    seed: int,
    nominal_gbps: float = 1.0,
) -> dict[int, NodeLink]:
    rng = random.Random(seed)
    nominal = nominal_gbps * 1e9 / 8
    links: dict[int, NodeLink] = {}
    for node_id in range(node_count):
        # Bounded heterogeneity avoids implausible zero/near-zero links while
        # ensuring different exit orders have measurably different latency.
        factor = min(1.35, max(0.55, rng.lognormvariate(-0.05, 0.22)))
        down_factor = min(1.40, max(0.60, rng.lognormvariate(0.0, 0.18)))
        links[node_id] = NodeLink(
            upload_bytes_s=nominal * factor,
            download_bytes_s=nominal * down_factor,
            rtt_s=rng.uniform(0.001, 0.008),
        )
    return links


@dataclass
class RecoveryCost:
    success: bool
    network_bytes: int = 0
    latency_s: float = 0.0
    verified_fragments: int = 0
    rejected_fragments: int = 0

    @classmethod
    def failure(cls) -> "RecoveryCost":
        return cls(False)


@dataclass
class Fragment:
    fragment_id: int
    group_id: int
    index: int
    size_bytes: int
    node_id: int
    depth: int
    child_group_id: int | None = None
    is_replica: bool = False


@dataclass
class Group:
    group_id: int
    source_size_bytes: int
    k: int
    fragment_ids: list[int]
    parent_fragment_id: int | None


@dataclass
class RepairResult:
    success: bool
    network_bytes: int
    source_bytes: int
    latency_s: float
    encoded_bytes: int
    compaction: bool = False


class TreeRepairStorage:
    """Logical fragment tree with byte-accurate sizes and calibrated timing."""

    def __init__(
        self,
        *,
        node_count: int,
        block_count: int,
        block_size_bytes: int,
        links: dict[int, NodeLink],
        calibration: Calibration,
        depth_limit: int | None,
    ):
        self.initial_node_count = node_count
        self.block_count = block_count
        self.block_size_bytes = block_size_bytes
        self.links = links
        self.calibration = calibration
        self.depth_limit = depth_limit
        self.active_nodes: set[int] = set(range(node_count))
        self.groups: dict[int, Group] = {}
        self.fragments: dict[int, Fragment] = {}
        self.node_fragments: dict[int, set[int]] = {
            node_id: set() for node_id in range(node_count)
        }
        self.root_group_ids: list[int] = []
        self._next_group_id = 0
        self._next_fragment_id = 0
        self._initialize_roots()

    def _initialize_roots(self) -> None:
        active = sorted(self.active_nodes)
        for _ in range(self.block_count):
            group_id, _ = self._create_group(
                source_size_bytes=self.block_size_bytes,
                target_nodes=active,
                parent_fragment_id=None,
                depth=0,
            )
            self.root_group_ids.append(group_id)

    def _create_group(
        self,
        *,
        source_size_bytes: int,
        target_nodes: list[int],
        parent_fragment_id: int | None,
        depth: int,
    ) -> tuple[int, int]:
        m = len(target_nodes)
        if m == 0:
            raise ValueError("cannot create a stripe without active nodes")
        k = min(m, adaptive_k(m, source_size_bytes))
        shard_size = math.ceil(source_size_bytes / k)
        group_id = self._next_group_id
        self._next_group_id += 1
        fragment_ids: list[int] = []
        for index, node_id in enumerate(target_nodes):
            fragment_id = self._next_fragment_id
            self._next_fragment_id += 1
            self.fragments[fragment_id] = Fragment(
                fragment_id=fragment_id,
                group_id=group_id,
                index=index,
                size_bytes=shard_size,
                node_id=node_id,
                depth=depth,
            )
            self.node_fragments[node_id].add(fragment_id)
            fragment_ids.append(fragment_id)
        self.groups[group_id] = Group(
            group_id=group_id,
            source_size_bytes=source_size_bytes,
            k=k,
            fragment_ids=fragment_ids,
            parent_fragment_id=parent_fragment_id,
        )
        return group_id, m * shard_size

    def _direct_fragment_cost(
        self,
        fragment: Fragment,
        requester_node: int,
    ) -> RecoveryCost:
        provider = self.links[fragment.node_id]
        requester = self.links[requester_node]
        bandwidth = min(provider.upload_bytes_s, requester.download_bytes_s)
        transfer = fragment.size_bytes / bandwidth + provider.rtt_s
        verification = fragment.size_bytes / self.calibration.fingerprint_bytes_s
        return RecoveryCost(
            True,
            network_bytes=fragment.size_bytes,
            latency_s=transfer + verification,
            verified_fragments=1,
        )

    def recover_fragment(
        self,
        fragment_id: int,
        *,
        requester_node: int,
        corrupt_nodes: set[int] | None = None,
        rng: random.Random | None = None,
    ) -> RecoveryCost:
        fragment = self.fragments[fragment_id]
        corrupt_nodes = corrupt_nodes or set()
        if fragment.node_id in self.active_nodes:
            direct = self._direct_fragment_cost(fragment, requester_node)
            if fragment.node_id in corrupt_nodes:
                direct.success = False
                direct.rejected_fragments = 1
                return direct
            return direct
        if fragment.child_group_id is None:
            return RecoveryCost.failure()
        return self.recover_group(
            fragment.child_group_id,
            requester_node=requester_node,
            corrupt_nodes=corrupt_nodes,
            rng=rng,
        )

    def recover_group(
        self,
        group_id: int,
        *,
        requester_node: int,
        corrupt_nodes: set[int] | None = None,
        rng: random.Random | None = None,
        exclude_fragment_id: int | None = None,
    ) -> RecoveryCost:
        group = self.groups[group_id]
        corrupt_nodes = corrupt_nodes or set()
        rng = rng or random.Random(0)
        candidates = [
            fragment_id
            for fragment_id in group.fragment_ids
            if fragment_id != exclude_fragment_id
        ]
        rng.shuffle(candidates)

        successes: list[RecoveryCost] = []
        attempted_bytes = 0
        rejected = 0
        verified = 0
        for fragment_id in candidates:
            cost = self.recover_fragment(
                fragment_id,
                requester_node=requester_node,
                corrupt_nodes=corrupt_nodes,
                rng=rng,
            )
            attempted_bytes += cost.network_bytes
            rejected += cost.rejected_fragments
            verified += cost.verified_fragments
            if cost.success:
                successes.append(cost)
            if len(successes) >= group.k:
                break
        if len(successes) < group.k:
            return RecoveryCost(
                False,
                network_bytes=attempted_bytes,
                latency_s=max((cost.latency_s for cost in successes), default=0.0),
                verified_fragments=verified,
                rejected_fragments=rejected,
            )

        selected = successes[: group.k]
        decode_s = group.source_size_bytes / self.calibration.decode_bytes_s
        # Downloads within one stripe are parallel; nested recovery costs remain
        # inside each selected fragment's latency.
        latency = max(cost.latency_s for cost in selected) + decode_s
        return RecoveryCost(
            True,
            network_bytes=attempted_bytes,
            latency_s=latency,
            verified_fragments=verified,
            rejected_fragments=rejected,
        )

    def _encode_latency(self, source_bytes: int, encoded_bytes: int, sender: int) -> float:
        compute = source_bytes / self.calibration.encode_bytes_s
        fingerprint = encoded_bytes / self.calibration.fingerprint_bytes_s
        transfer = encoded_bytes / self.links[sender].upload_bytes_s
        return compute + fingerprint + transfer + self.links[sender].rtt_s

    def _requires_compaction(self, departing_fragments: Iterable[int]) -> bool:
        if self.depth_limit is None:
            return False
        return any(
            self.fragments[fragment_id].depth + 1 > self.depth_limit
            for fragment_id in departing_fragments
        )

    def _clear_and_reencode_roots(
        self,
        *,
        read_costs: list[RecoveryCost],
        coordinator: int,
    ) -> RepairResult:
        if any(not cost.success for cost in read_costs):
            return RepairResult(False, 0, 0, 0.0, 0, compaction=True)
        read_bytes = sum(cost.network_bytes for cost in read_costs)
        read_latency = sum(cost.latency_s for cost in read_costs)

        self.groups.clear()
        self.fragments.clear()
        self.root_group_ids.clear()
        for fragment_set in self.node_fragments.values():
            fragment_set.clear()
        encoded_bytes = 0
        active = sorted(self.active_nodes)
        for _ in range(self.block_count):
            group_id, stored = self._create_group(
                source_size_bytes=self.block_size_bytes,
                target_nodes=active,
                parent_fragment_id=None,
                depth=0,
            )
            self.root_group_ids.append(group_id)
            encoded_bytes += stored
        logical_bytes = self.block_count * self.block_size_bytes
        latency = read_latency + self._encode_latency(
            logical_bytes, encoded_bytes, coordinator
        )
        return RepairResult(
            True,
            network_bytes=read_bytes + encoded_bytes,
            source_bytes=logical_bytes,
            latency_s=latency,
            encoded_bytes=encoded_bytes,
            compaction=True,
        )

    def join_node(self, node_id: int, *, rng: random.Random) -> dict[str, float]:
        """Attach a joining node as a replica holder (the join path of Section 3.5).

        The node copies the least replicated shard at the deepest populated level;
        replicas add durability and storage but no independent rows, so they never
        trigger a repair when they are lost.
        """
        if node_id in self.active_nodes:
            raise ValueError(f"node {node_id} is already active")
        self.active_nodes.add(node_id)
        self.node_fragments[node_id] = set()
        candidates = [
            fragment
            for fragment in self.fragments.values()
            if fragment.node_id in self.active_nodes and not fragment.is_replica
        ]
        if not candidates:
            return {"network_bytes": 0, "latency_s": 0.0}
        counts: dict[tuple[int, int], int] = {}
        for fragment in candidates:
            key = (fragment.group_id, fragment.index)
            counts[key] = counts.get(key, 0) + 1
        target = min(
            candidates,
            key=lambda f: (
                -f.depth,
                counts[(f.group_id, f.index)],
                f.index,
                f.fragment_id,
            ),
        )
        replica = Fragment(
            fragment_id=self._next_fragment_id,
            group_id=target.group_id,
            index=target.index,
            size_bytes=target.size_bytes,
            node_id=node_id,
            depth=target.depth,
            child_group_id=target.child_group_id,
            is_replica=True,
        )
        self._next_fragment_id += 1
        self.fragments[replica.fragment_id] = replica
        self.node_fragments[node_id].add(replica.fragment_id)
        link = self.links.get(target.node_id) or self.links[min(self.links)]
        latency = target.size_bytes / link.upload_bytes_s + link.rtt_s
        return {"network_bytes": target.size_bytes, "latency_s": latency}

    def exit_node(
        self,
        node_id: int,
        *,
        graceful: bool,
        rng: random.Random,
    ) -> RepairResult:
        if node_id not in self.active_nodes:
            raise ValueError(f"node {node_id} is not active")
        departing = sorted(
            fragment_id
            for fragment_id in self.node_fragments[node_id]
            if not self.fragments[fragment_id].is_replica
        )
        for fragment_id in list(self.node_fragments[node_id]):
            if self.fragments[fragment_id].is_replica:
                del self.fragments[fragment_id]
        self.node_fragments[node_id] = set()
        self.active_nodes.remove(node_id)
        if not self.active_nodes:
            return RepairResult(False, 0, 0, 0.0, 0)
        coordinator = min(self.active_nodes)

        if self._requires_compaction(departing):
            read_costs = [
                self.recover_group(
                    group_id,
                    requester_node=coordinator,
                    rng=rng,
                )
                for group_id in self.root_group_ids
            ]
            return self._clear_and_reencode_roots(
                read_costs=read_costs,
                coordinator=coordinator,
            )

        total_network = 0
        total_source = 0
        total_latency = 0.0
        total_encoded = 0
        active = sorted(self.active_nodes)
        for fragment_id in departing:
            fragment = self.fragments[fragment_id]
            reconstruction = RecoveryCost(True)
            if not graceful:
                reconstruction = self.recover_group(
                    fragment.group_id,
                    requester_node=coordinator,
                    rng=rng,
                    exclude_fragment_id=fragment_id,
                )
                if not reconstruction.success:
                    return RepairResult(
                        False,
                        total_network + reconstruction.network_bytes,
                        total_source,
                        total_latency + reconstruction.latency_s,
                        total_encoded,
                    )
            child_group_id, encoded_bytes = self._create_group(
                source_size_bytes=fragment.size_bytes,
                target_nodes=active,
                parent_fragment_id=fragment_id,
                depth=fragment.depth + 1,
            )
            fragment.child_group_id = child_group_id
            total_source += fragment.size_bytes
            total_encoded += encoded_bytes
            total_network += reconstruction.network_bytes + encoded_bytes
            total_latency += reconstruction.latency_s + self._encode_latency(
                fragment.size_bytes, encoded_bytes, coordinator
            )
        return RepairResult(
            True,
            network_bytes=total_network,
            source_bytes=total_source,
            latency_s=total_latency,
            encoded_bytes=total_encoded,
        )

    def retrieve_ledger(
        self,
        *,
        corrupt_nodes: set[int] | None = None,
        rng: random.Random | None = None,
    ) -> RecoveryCost:
        if not self.active_nodes:
            return RecoveryCost.failure()
        requester = min(self.active_nodes)
        costs = [
            self.recover_group(
                group_id,
                requester_node=requester,
                corrupt_nodes=corrupt_nodes,
                rng=rng,
            )
            for group_id in self.root_group_ids
        ]
        return RecoveryCost(
            success=all(cost.success for cost in costs),
            network_bytes=sum(cost.network_bytes for cost in costs),
            latency_s=sum(cost.latency_s for cost in costs),
            verified_fragments=sum(cost.verified_fragments for cost in costs),
            rejected_fragments=sum(cost.rejected_fragments for cost in costs),
        )

    @property
    def storage_bytes(self) -> int:
        return sum(
            fragment.size_bytes
            for fragment in self.fragments.values()
            if fragment.node_id in self.active_nodes
        )

    @property
    def max_depth(self) -> int:
        active_depths = [
            fragment.depth
            for fragment in self.fragments.values()
            if fragment.node_id in self.active_nodes
        ]
        return max(active_depths, default=0)

    @property
    def active_fragment_count(self) -> int:
        return sum(
            1
            for fragment in self.fragments.values()
            if fragment.node_id in self.active_nodes
        )


class FullReencodeStorage:
    """Optimistic full-ledger re-encoding lower bound for comparison."""

    def __init__(
        self,
        *,
        method: str,
        node_count: int,
        block_count: int,
        block_size_bytes: int,
        links: dict[int, NodeLink],
        calibration: Calibration,
        k_policy: Callable[[int], int],
    ):
        self.method = method
        self.block_count = block_count
        self.block_size_bytes = block_size_bytes
        self.links = links
        self.calibration = calibration
        self.k_policy = k_policy
        self.active_nodes = set(range(node_count))
        self.k = self.k_policy(node_count)

    @property
    def logical_bytes(self) -> int:
        return self.block_count * self.block_size_bytes

    @property
    def storage_bytes(self) -> int:
        m = len(self.active_nodes)
        shard = math.ceil(self.block_size_bytes / self.k)
        return self.block_count * m * shard

    def exit_node(self, node_id: int) -> RepairResult:
        self.active_nodes.remove(node_id)
        if not self.active_nodes:
            return RepairResult(False, 0, 0, 0.0, 0)
        coordinator = min(self.active_nodes)
        read_bytes = self.logical_bytes
        self.k = min(len(self.active_nodes), self.k_policy(len(self.active_nodes)))
        write_bytes = self.storage_bytes
        link = self.links[coordinator]
        read_s = read_bytes / link.download_bytes_s + link.rtt_s
        decode_s = read_bytes / self.calibration.decode_bytes_s
        encode_s = read_bytes / self.calibration.encode_bytes_s
        fingerprint_s = write_bytes / self.calibration.fingerprint_bytes_s
        write_s = write_bytes / link.upload_bytes_s + link.rtt_s
        return RepairResult(
            True,
            network_bytes=read_bytes + write_bytes,
            source_bytes=read_bytes,
            latency_s=read_s + decode_s + encode_s + fingerprint_s + write_s,
            encoded_bytes=write_bytes,
        )

    def join_node(self, node_id: int) -> None:
        """Restore membership and the coding parameter after a replacement join."""
        self.active_nodes.add(node_id)
        self.k = min(len(self.active_nodes), self.k_policy(len(self.active_nodes)))

    def retrieve_ledger(self) -> RecoveryCost:
        if not self.active_nodes:
            return RecoveryCost.failure()
        requester = min(self.active_nodes)
        link = self.links[requester]
        network_bytes = self.logical_bytes
        latency = (
            network_bytes / link.download_bytes_s
            + link.rtt_s
            + network_bytes / self.calibration.decode_bytes_s
        )
        return RecoveryCost(True, network_bytes, latency)

    @property
    def max_depth(self) -> int:
        return 0

    @property
    def active_fragment_count(self) -> int:
        return self.block_count * len(self.active_nodes)
