"""Shared WSN round mechanics, independent of the routing protocol."""

from __future__ import annotations

import math
import random
from collections.abc import Iterator
from itertools import pairwise

from wsn_sim.config import SimulationConfig
from wsn_sim.models import Node, RoundTraffic, RunResult
from wsn_sim.protocols import PegasisProtocol, Protocol


class WSNSimulation:
    """Run one protocol on one reproducible network realization."""

    def __init__(self, config: SimulationConfig, protocol: Protocol) -> None:
        self.config = config
        self.protocol = protocol
        self._paper_clustering = config.atreen_paper_method and protocol.uses_k_opt
        multipath = config.multipath_j_per_bit_m4
        self._crossover_m = (
            math.sqrt(config.amplifier_j_per_bit_m2 / multipath)
            if multipath is not None
            else math.inf
        )

    def run(self, seed: int) -> RunResult:
        topology_rng = random.Random(seed)
        election_rng = random.Random(seed + 1_000_003)
        sensor_rng = random.Random(seed + 2_000_033)
        nodes = self._create_nodes(topology_rng)
        previous_sensor_values = [sensor_rng.uniform(0.0, 100.0) for _ in nodes]

        trajectory: list[dict[str, float | int]] = []
        totals = {
            "transmissions": 0,
            "readings_available": 0,
            "readings_delivered": 0,
            "packets_sent": 0,
            "packets_received": 0,
            "cluster_head_rounds": 0,
            "held_readings": 0,
        }
        milestones: dict[str, int | None] = {"FND": None, "HND": None, "LND": None}
        coverage_at: dict[str, float | None] = {
            "FND": None,
            "HND": None,
            "LND": None,
        }
        hnd_dead_target = math.ceil(self.config.node_count / 2)
        chain: list[Node] = []

        for round_index in range(self.config.max_rounds):
            alive_nodes = [node for node in nodes if node.energy_j > 0.0]
            if not alive_nodes:
                break

            election_draws = [election_rng.random() for _ in nodes]
            if round_index == 0:
                current_sensor_values = previous_sensor_values[:]
            else:
                current_sensor_values = [sensor_rng.uniform(0.0, 100.0) for _ in nodes]
            delta_data = [
                abs(current_sensor_values[i] - previous_sensor_values[i])
                for i in range(len(nodes))
            ]
            previous_sensor_values = current_sensor_values

            if isinstance(self.protocol, PegasisProtocol):
                if len(chain) != len(alive_nodes):
                    chain = self.protocol.build_chain(alive_nodes, self.config)
                leader = self.protocol.leader(alive_nodes, round_index)
                traffic = self._pegasis_round(chain, leader)
            else:
                traffic = self._cluster_round(
                    alive_nodes, round_index, election_draws, delta_data
                )

            transmissions_this_round = (
                traffic.local_transmissions + traffic.bs_transmissions
            )
            totals["transmissions"] += transmissions_this_round
            totals["packets_sent"] += transmissions_this_round
            # Ideal channel: all packets sent in this round are received.
            totals["packets_received"] += transmissions_this_round
            totals["readings_available"] += len(alive_nodes)
            totals["readings_delivered"] += len(alive_nodes) - traffic.held_readings
            totals["cluster_head_rounds"] += traffic.bs_transmissions
            totals["held_readings"] += traffic.held_readings

            previous_energy = [node.energy_j for node in nodes]
            for node in alive_nodes:
                node.energy_j = max(
                    0.0, node.energy_j - traffic.energy_costs_j[node.node_id]
                )
            energy_consumed_j = sum(
                previous_energy[i] - nodes[i].energy_j for i in range(len(nodes))
            )
            alive_after = [node for node in nodes if node.energy_j > 0.0]
            dead_count = self.config.node_count - len(alive_after)
            round_number = round_index + 1

            for label, target in (
                ("FND", 1),
                ("HND", hnd_dead_target),
                ("LND", self.config.node_count),
            ):
                if milestones[label] is None and dead_count >= target:
                    milestones[label] = round_number
                    coverage_at[label] = self._coverage_fraction(alive_after)

            trajectory.append(
                {
                    "round": round_number,
                    "alive_nodes": len(alive_after),
                    "residual_energy_j": sum(node.energy_j for node in nodes),
                    "round_energy_consumed_j": energy_consumed_j,
                    "member_transmissions": traffic.local_transmissions,
                    "ch_transmissions": traffic.bs_transmissions,
                    "held_member_readings": traffic.held_readings,
                    "mean_decision_score": traffic.mean_score,
                    "adaptive_threshold": traffic.adaptive_threshold,
                    "cumulative_transmissions": totals["transmissions"],
                }
            )
            if not alive_after:
                break

        final_energy_j = sum(node.energy_j for node in nodes)
        energy_consumed_j = (
            self.config.node_count * self.config.initial_energy_j - final_energy_j
        )
        completed = milestones["LND"] is not None
        summary: dict[str, object] = {
            "protocol": self.protocol.name,
            "run": 0,
            "seed": seed,
            "final_round": len(trajectory),
            "FND_round": milestones["FND"],
            "HND_round": milestones["HND"],
            "LND_round": milestones["LND"],
            "total_transmissions": totals["transmissions"],
            "network_energy_consumed_j": energy_consumed_j,
            "mean_energy_consumed_per_round_j": (
                energy_consumed_j / len(trajectory) if trajectory else 0.0
            ),
            "final_residual_energy_j": final_energy_j,
            "TSR": (
                totals["readings_delivered"] / totals["readings_available"]
                if totals["readings_available"]
                else 0.0
            ),
            "PDR": (
                totals["packets_received"] / totals["packets_sent"]
                if totals["packets_sent"]
                else 0.0
            ),
            "mean_cluster_heads_per_round": (
                totals["cluster_head_rounds"] / len(trajectory) if trajectory else 0.0
            ),
            "held_readings": totals["held_readings"],
            "coverage_at_FND": coverage_at["FND"],
            "coverage_at_HND": coverage_at["HND"],
            "coverage_at_LND": coverage_at["LND"],
        }
        return RunResult(summary=summary, trajectory=trajectory, completed=completed)

    def _cluster_round(
        self,
        alive_nodes: list[Node],
        round_index: int,
        election_draws: list[float],
        delta_data: list[float],
    ) -> RoundTraffic:
        residual_energy = sum(node.energy_j for node in alive_nodes)
        k_opt = (
            self._optimal_cluster_count(alive_nodes)
            if self.protocol.uses_k_opt
            else 1.0
        )
        cluster_heads = self._elect_cluster_heads(
            alive_nodes,
            round_index,
            election_draws,
            k_opt,
            residual_energy / self.config.node_count,
        )
        for node in cluster_heads:
            node.last_ch_round = round_index
        member_counts = {node.node_id: 0 for node in cluster_heads}
        members = [node for node in alive_nodes if node.node_id not in member_counts]
        adaptive_threshold = self.protocol.adaptive_threshold(
            residual_energy / len(alive_nodes), self.config
        )
        costs_j = [0.0] * self.config.node_count
        held_readings = 0
        score_total = 0.0
        for node, head in self._associate_members(members, cluster_heads):
            distance = self._distance(node, head)
            should_transmit, score, _ = self.protocol.member_transmission_decision(
                node,
                distance,
                delta_data[node.node_id],
                adaptive_threshold,
                self.config,
            )
            if score is not None:
                score_total += score
            if should_transmit:
                costs_j[node.node_id] += self._tx_energy_j(distance)
                costs_j[head.node_id] += self._rx_energy_j()
                member_counts[head.node_id] += 1
            else:
                held_readings += 1

        for head in cluster_heads:
            packet_count = member_counts[head.node_id] + 1
            costs_j[head.node_id] += (
                packet_count
                * self.config.packet_bits
                * self.config.aggregation_j_per_bit
            )
            costs_j[head.node_id] += self._tx_energy_j(self._distance_to_bs(head))

        return RoundTraffic(
            energy_costs_j=costs_j,
            local_transmissions=len(members) - held_readings,
            bs_transmissions=len(cluster_heads),
            held_readings=held_readings,
            mean_score=score_total / len(members)
            if members and self.protocol.uses_k_opt
            else 0.0,
            adaptive_threshold=adaptive_threshold,
        )

    def _pegasis_round(self, chain: list[Node], leader: Node) -> RoundTraffic:
        costs_j = [0.0] * self.config.node_count
        leader_index = chain.index(leader)
        for index, (left, right) in enumerate(pairwise(chain)):
            sender, receiver = (left, right) if index < leader_index else (right, left)
            costs_j[sender.node_id] += self._tx_energy_j(
                self._distance(sender, receiver)
            )
            costs_j[receiver.node_id] += self._rx_energy_j()
            costs_j[receiver.node_id] += (
                self.config.packet_bits * self.config.aggregation_j_per_bit
            )
        costs_j[leader.node_id] += self._tx_energy_j(self._distance_to_bs(leader))
        return RoundTraffic(
            costs_j, local_transmissions=len(chain) - 1, bs_transmissions=1
        )

    def _distance_to_bs(self, node: Node) -> float:
        return math.hypot(
            node.x_m - self.config.base_station_x_m,
            node.y_m - self.config.base_station_y_m,
        )

    def _create_nodes(self, rng: random.Random) -> list[Node]:
        return [
            Node(
                node_id=node_id,
                x_m=rng.random() * self.config.area_width_m,
                y_m=rng.random() * self.config.area_height_m,
                energy_j=self.config.initial_energy_j,
                last_ch_round=-self.config.epoch_length,
            )
            for node_id in range(self.config.node_count)
        ]

    def _elect_cluster_heads(
        self,
        alive_nodes: list[Node],
        round_index: int,
        election_draws: list[float],
        k_opt: float,
        mean_energy_j: float,
    ) -> list[Node]:
        eligible = []
        cluster_heads = []
        for node in alive_nodes:
            epoch, threshold = self.protocol.election_parameters(
                node, round_index, mean_energy_j, k_opt, self.config
            )
            if node.last_ch_round >= 0 and round_index - node.last_ch_round < epoch:
                continue
            eligible.append(node)
            if election_draws[node.node_id] < threshold:
                cluster_heads.append(node)

        if not cluster_heads:
            # Keep the round defined if random election returns no CH.
            pool = eligible or alive_nodes
            cluster_heads = [min(pool, key=lambda node: election_draws[node.node_id])]
        return cluster_heads

    def _optimal_cluster_count(self, alive_nodes: list[Node]) -> float:
        mean_distance_sq = sum(
            (node.x_m - self.config.base_station_x_m) ** 2
            + (node.y_m - self.config.base_station_y_m) ** 2
            for node in alive_nodes
        ) / len(alive_nodes)
        field_side_m = max(self.config.area_width_m, self.config.area_height_m)
        cluster_factor = math.sqrt(self.config.node_count / (2.0 * math.pi))
        distance_sq = max(mean_distance_sq, 1e-12)
        if self._paper_clustering:
            distance_rms = math.sqrt(distance_sq)
            if distance_rms < self._crossover_m:
                # Minimizing the d² energy terms with Eq. (5) gives L/d, rather than the printed L/d².
                return cluster_factor * field_side_m / distance_rms
            return cluster_factor * self._crossover_m * field_side_m / distance_sq
        ratio = math.sqrt(
            self.config.amplifier_j_per_bit_m2
            / self.config.atreen_epsilon_mp_j_per_bit_m4
        )
        return cluster_factor * ratio * field_side_m / distance_sq

    def _associate_members(
        self, members: list[Node], cluster_heads: list[Node]
    ) -> Iterator[tuple[Node, Node]]:
        if not self._paper_clustering:
            for node in members:
                yield node, self._nearest_cluster_head(node, cluster_heads)
            return

        capacity = math.ceil(len(members) / len(cluster_heads))
        candidates = cluster_heads.copy()
        assigned = {head.node_id: 0 for head in candidates}
        for node in members:
            head = self._nearest_cluster_head(node, candidates)
            assigned[head.node_id] += 1
            if assigned[head.node_id] == capacity:
                candidates.remove(head)
            yield node, head

    def _nearest_cluster_head(self, node: Node, cluster_heads: list[Node]) -> Node:
        return min(
            cluster_heads,
            key=lambda candidate: (
                (node.x_m - candidate.x_m) ** 2 + (node.y_m - candidate.y_m) ** 2
            ),
        )

    @staticmethod
    def _distance(first: Node, second: Node) -> float:
        return math.hypot(first.x_m - second.x_m, first.y_m - second.y_m)

    def _tx_energy_j(self, distance_m: float) -> float:
        config = self.config
        electronics_j = config.packet_bits * config.electronics_j_per_bit
        if distance_m < self._crossover_m:
            amplifier_j = (
                config.packet_bits * config.amplifier_j_per_bit_m2 * distance_m**2
            )
        else:
            assert config.multipath_j_per_bit_m4 is not None
            amplifier_j = (
                config.packet_bits * config.multipath_j_per_bit_m4 * distance_m**4
            )
        return electronics_j + amplifier_j

    def _rx_energy_j(self) -> float:
        return self.config.packet_bits * self.config.electronics_j_per_bit

    def _coverage_fraction(self, alive_nodes: list[Node]) -> float:
        nx = max(
            1, math.ceil(self.config.area_width_m / self.config.coverage_grid_step_m)
        )
        ny = max(
            1, math.ceil(self.config.area_height_m / self.config.coverage_grid_step_m)
        )
        radius_sq = self.config.sensing_radius_m**2
        covered = 0
        for gy in range(ny):
            y = (gy + 0.5) * self.config.area_height_m / ny
            for gx in range(nx):
                x = (gx + 0.5) * self.config.area_width_m / nx
                if any(
                    (x - node.x_m) ** 2 + (y - node.y_m) ** 2 <= radius_sq
                    for node in alive_nodes
                ):
                    covered += 1
        return covered / (nx * ny)
