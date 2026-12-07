"""Protocol-specific decisions kept separate from the shared radio simulation."""

from __future__ import annotations

from wsn_sim.config import SimulationConfig
from wsn_sim.models import Node


class Protocol:
    name = "Protocol"
    uses_k_opt = False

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


class AtreenProposedProtocol(Protocol):
    name = "ATREEN+Usulan"
    uses_k_opt = True

    def election_probability(
        self, base_threshold: float, node: Node, k_opt: float, config: SimulationConfig
    ) -> float:
        energy_ratio = node.energy_j / config.initial_energy_j
        return min(1.0, base_threshold * energy_ratio * k_opt)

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
