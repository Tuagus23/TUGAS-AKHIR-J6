"""Protocol-specific decisions kept separate from the shared radio simulation."""

from __future__ import annotations

from wsn_sim.config import SimulationConfig
from wsn_sim.models import Node


class Protocol:
    name = "Protocol"
    uses_k_opt = False

    def election_parameters(
        self,
        node: Node,
        round_index: int,
        mean_energy_j: float,
        k_opt: float,
        config: SimulationConfig,
    ) -> tuple[float, float]:
        """Return the CH rotation interval and election threshold."""
        epoch = config.epoch_length
        phase = round_index % epoch
        base_threshold = config.p_opt / (1.0 - config.p_opt * phase)
        return epoch, self.election_probability(base_threshold, node, k_opt, config)

    def election_probability(
        self, base_threshold: float, node: Node, k_opt: float, config: SimulationConfig
    ) -> float:
        return min(1.0, base_threshold)

    def adaptive_threshold(
        self, mean_network_energy_j: float, config: SimulationConfig
    ) -> float:
        return 0.0

    def member_transmission_decision(
        self,
        node: Node,
        distance_to_ch_m: float,
        delta_data: float,
        adaptive_threshold: float,
        config: SimulationConfig,
    ) -> tuple[bool, float | None, float]:
        """Return send/hold, optional SAW score, and the active threshold."""
        return True, None, 0.0


class LeachProtocol(Protocol):
    name = "LEACH"


class DeecProtocol(Protocol):
    """Residual energy election under the experiment's uniform initial energy."""

    name = "DEEC"

    def election_parameters(
        self,
        node: Node,
        round_index: int,
        mean_energy_j: float,
        k_opt: float,
        config: SimulationConfig,
    ) -> tuple[float, float]:
        probability = min(1.0, config.p_opt * (node.energy_j / mean_energy_j))
        if probability <= 0.0:
            return float("inf"), 0.0
        epoch = 1.0 / probability
        denominator = 1.0 - probability * (round_index % epoch)
        threshold = 1.0 if denominator <= probability else probability / denominator
        return epoch, threshold


class PegasisProtocol(Protocol):
    """A greedy chain whose live nodes rotate the transmission to the BS."""

    name = "PEGASIS"

    @staticmethod
    def build_chain(nodes: list[Node], config: SimulationConfig) -> list[Node]:
        remaining = nodes.copy()
        farthest = max(
            remaining,
            key=lambda node: (
                (node.x_m - config.base_station_x_m) ** 2
                + (node.y_m - config.base_station_y_m) ** 2
            ),
        )
        chain = [farthest]
        remaining.remove(farthest)
        while remaining:
            tail = chain[-1]
            nearest = min(
                remaining,
                key=lambda node: (
                    (node.x_m - tail.x_m) ** 2 + (node.y_m - tail.y_m) ** 2
                ),
            )
            chain.append(nearest)
            remaining.remove(nearest)
        return chain

    @staticmethod
    def leader(alive_nodes: list[Node], round_index: int) -> Node:
        return alive_nodes[round_index % len(alive_nodes)]


class AtreenProtocol(Protocol):
    """ATREEN cluster-head selection with all members transmitting."""

    name = "ATREEN"
    uses_k_opt = True

    def election_probability(
        self, base_threshold: float, node: Node, k_opt: float, config: SimulationConfig
    ) -> float:
        energy_ratio = node.energy_j / config.initial_energy_j
        return min(1.0, base_threshold * energy_ratio * k_opt)


class AtreenProposedProtocol(AtreenProtocol):
    """Add SAW filtering to the shared ATREEN cluster-head selection."""

    name = "ATREEN+Usulan"

    def adaptive_threshold(
        self, mean_network_energy_j: float, config: SimulationConfig
    ) -> float:
        return config.threshold_t0 * (
            1.0
            + config.threshold_alpha
            * (1.0 - mean_network_energy_j / config.initial_energy_j)
        )

    def member_transmission_decision(
        self,
        node: Node,
        distance_to_ch_m: float,
        delta_data: float,
        adaptive_threshold: float,
        config: SimulationConfig,
    ) -> tuple[bool, float, float]:
        energy_norm = min(1.0, max(0.0, node.energy_j / config.initial_energy_j))
        data_norm = min(1.0, delta_data / config.delta_data_reference)
        distance_norm = min(
            1.0,
            max(0.0, 1.0 - distance_to_ch_m / config.effective_distance_reference_m),
        )

        w_energy, w_data, w_distance = config.weights
        score = w_energy * energy_norm + w_data * data_norm + w_distance * distance_norm
        return score >= adaptive_threshold, score, adaptive_threshold


def comparison_protocols() -> tuple[Protocol, ...]:
    return LeachProtocol(), DeecProtocol(), PegasisProtocol(), AtreenProposedProtocol()
