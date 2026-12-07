"""Simulation parameters and their validation."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class SimulationConfig:
    node_count: int = 100
    area_width_m: float = 100.0
    area_height_m: float = 100.0
    base_station_x_m: float = 50.0
    base_station_y_m: float = 200.0
    initial_energy_j: float = 2.0
    electronics_j_per_bit: float = 50e-9
    amplifier_j_per_bit_m2: float = 100e-12
    aggregation_j_per_bit: float = 10e-9
    packet_bits: int = 4000
    p_opt: float = 0.05
    max_rounds: int = 6000
    repetitions: int = 30
    seed: int = 2026
    sensing_radius_m: float = 15.0
    coverage_grid_step_m: float = 5.0
    weights: tuple[float, float, float] = (0.40, 0.40, 0.20)
    threshold_t0: float = 0.50
    threshold_alpha: float = 0.20
    delta_data_reference: float = 100.0
    distance_reference_m: float | None = None
    # The proposal omits this value; ATREEN's k_opt formula needs it.
    atreen_epsilon_mp_j_per_bit_m4: float = 0.0013e-12
    # None keeps the proposal's reported single-slope radio model.
    multipath_j_per_bit_m4: float | None = None
    atreen_paper_method: bool = False

    @property
    def epoch_length(self) -> int:
        epoch = round(1.0 / self.p_opt)
        if epoch < 1 or not math.isclose(1.0 / self.p_opt, epoch, abs_tol=1e-9):
            raise ValueError(
                "p_opt must be the reciprocal of an integer, such as 0.05 or 0.1"
            )
        return epoch

    @property
    def effective_distance_reference_m(self) -> float:
        return self.distance_reference_m or math.hypot(
            self.area_width_m, self.area_height_m
        )

    def validate(self) -> None:
        if self.node_count < 2:
            raise ValueError("node_count must be at least 2")
        if self.area_width_m <= 0 or self.area_height_m <= 0:
            raise ValueError("area dimensions must be positive")
        if not 0 < self.p_opt < 1:
            raise ValueError("p_opt must be between 0 and 1")
        if self.initial_energy_j <= 0 or self.packet_bits <= 0:
            raise ValueError("initial energy and packet size must be positive")
        if (
            min(
                self.electronics_j_per_bit,
                self.amplifier_j_per_bit_m2,
                self.aggregation_j_per_bit,
                self.atreen_epsilon_mp_j_per_bit_m4,
            )
            <= 0
        ):
            raise ValueError("energy parameters must be positive")
        if self.multipath_j_per_bit_m4 is not None and self.multipath_j_per_bit_m4 <= 0:
            raise ValueError("multipath_j_per_bit_m4 must be positive")
        if self.max_rounds < 1 or self.repetitions < 1:
            raise ValueError("max_rounds and repetitions must be at least 1")
        if self.sensing_radius_m <= 0 or self.coverage_grid_step_m <= 0:
            raise ValueError("sensing radius and coverage grid step must be positive")
        if any(weight < 0 for weight in self.weights) or not math.isclose(
            sum(self.weights), 1.0
        ):
            raise ValueError("weights must be nonnegative and sum to 1")
        if (
            self.threshold_t0 < 0
            or self.threshold_alpha < 0
            or self.delta_data_reference <= 0
        ):
            raise ValueError("threshold and data-normalization parameters are invalid")
        if self.distance_reference_m is not None and self.distance_reference_m <= 0:
            raise ValueError("distance_reference_m must be positive")
        _ = self.epoch_length
