"""Small data objects used by each simulation run."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Node:
    node_id: int
    x_m: float
    y_m: float
    energy_j: float
    last_ch_round: int


@dataclass
class RunResult:
    summary: dict[str, object]
    trajectory: list[dict[str, float | int]]
    completed: bool


@dataclass
class RoundTraffic:
    energy_costs_j: list[float]
    local_transmissions: int
    bs_transmissions: int
    held_readings: int = 0
    mean_score: float = 0.0
    adaptive_threshold: float = 0.0
