"""Coordinate paired Monte Carlo runs and save their outputs."""

from __future__ import annotations

import json
import math
from dataclasses import asdict
from pathlib import Path
from typing import Any

from wsn_sim.config import SimulationConfig
from wsn_sim.models import RunResult
from wsn_sim.protocols import AtreenProposedProtocol, LeachProtocol, Protocol
from wsn_sim.reporting import (
    aggregate_round_metrics,
    mean_and_sd,
    write_aggregate_summary,
    write_csv,
    write_paired_comparison,
)
from wsn_sim.simulation import WSNSimulation
from wsn_sim.visualization import ComparisonDashboard, TopologyVisualizer


class ExperimentRunner:
    """Run protocols on the same seed for each paired repetition."""

    def __init__(
        self,
        config: SimulationConfig,
        protocols: tuple[Protocol, ...] | None = None,
    ) -> None:
        self.config = config
        self.protocols = protocols or (LeachProtocol(), AtreenProposedProtocol())
        self.results: list[RunResult] = []

    def run(self) -> list[RunResult]:
        for run_index in range(self.config.repetitions):
            seed = self.config.seed + run_index
            for protocol in self.protocols:
                result = WSNSimulation(self.config, protocol).run(seed)
                result.summary["run"] = run_index + 1
                self.results.append(result)
                print(
                    f"Run {run_index + 1:02d}/{self.config.repetitions} {protocol.name}: "
                    f"FND={result.summary['FND_round']}, "
                    f"HND={result.summary['HND_round']}, "
                    f"LND={result.summary['LND_round']}, "
                    f"transmissions={result.summary['total_transmissions']}"
                )
        return self.results

    def save(self, output_dir: Path) -> None:
        if not self.results:
            raise RuntimeError("Run the experiment before saving its results")
        output_dir.mkdir(parents=True, exist_ok=True)
        summaries = [result.summary for result in self.results]
        write_csv(
            output_dir / "per_run_summary.csv", list(summaries[0].keys()), summaries
        )
        aggregate_rows = write_aggregate_summary(
            output_dir / "aggregate_summary.csv", summaries
        )
        write_paired_comparison(output_dir / "paired_comparison.csv", summaries)

        round_rows: list[dict[str, Any]] = []
        for protocol in self.protocols:
            protocol_runs = [
                result
                for result in self.results
                if result.summary["protocol"] == protocol.name
            ]
            round_rows.extend(
                aggregate_round_metrics(protocol_runs, self.config.max_rounds)
            )
        write_csv(
            output_dir / "mean_round_metrics.csv",
            list(round_rows[0].keys()) if round_rows else ["round"],
            round_rows,
        )
        ComparisonDashboard(self.config).render(output_dir / "charts", aggregate_rows)
        seeds = sorted({int(result.summary["seed"]) for result in self.results})
        TopologyVisualizer(self.config).render_all(output_dir / "topologies", seeds)
        self._save_config(output_dir / "config_used.json")

    def print_summary(self) -> None:
        metrics = (
            "FND_round",
            "HND_round",
            "LND_round",
            "total_transmissions",
            "network_energy_consumed_j",
            "mean_energy_consumed_per_round_j",
            "mean_cluster_heads_per_round",
            "held_readings",
            "coverage_at_FND",
            "coverage_at_HND",
            "coverage_at_LND",
            "TSR",
            "PDR",
        )
        for protocol in self.protocols:
            protocol_runs = [
                result.summary
                for result in self.results
                if result.summary["protocol"] == protocol.name
            ]
            print(f"{protocol.name} summary (mean +/- sample SD)")
            for metric in metrics:
                values = [
                    float(row[metric])
                    for row in protocol_runs
                    if row.get(metric) is not None
                ]
                average, sd = mean_and_sd(values)
                print(f"  {metric}: {average:.4f} +/- {sd:.4f} (n={len(values)})")

    def _save_config(self, path: Path) -> None:
        config_data = asdict(self.config)
        config_data["radio_model"] = (
            "two_slope"
            if self.config.multipath_j_per_bit_m4 is not None
            else "single_slope_d2"
        )
        config_data["d0_m"] = (
            math.sqrt(
                self.config.amplifier_j_per_bit_m2 / self.config.multipath_j_per_bit_m4
            )
            if self.config.multipath_j_per_bit_m4 is not None
            else None
        )
        config_data["comparison_protocols"] = [
            protocol.name for protocol in self.protocols
        ]
        config_data["effective_distance_reference_m"] = (
            self.config.effective_distance_reference_m
        )
        config_data["atreen_k_opt_epsilon_mp_source"] = (
            "provisional 0.0013 pJ/(bit m^4); not specified in proposal"
        )
        config_data["data_generation"] = (
            "independent uniform[0,100] readings per node and round; first-round delta=0"
        )
        config_data["cluster_head_threshold_cap"] = "min(1, T_i)"
        path.write_text(json.dumps(config_data, indent=2), encoding="utf-8")
