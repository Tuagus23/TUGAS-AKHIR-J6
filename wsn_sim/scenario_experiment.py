"""Run paired LEACH/proposed-protocol experiments across scenario settings."""

from __future__ import annotations

import csv
import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, fields, replace
from functools import partial
from itertools import combinations
from pathlib import Path
from typing import Any

from wsn_sim.config import SimulationConfig
from wsn_sim.protocols import AtreenProposedProtocol, LeachProtocol, Protocol
from wsn_sim.reporting import mean_and_sd, write_csv
from wsn_sim.simulation import WSNSimulation
from wsn_sim.visualization import TopologyVisualizer


@dataclass(frozen=True)
class Scenario:
    """The initial energy and base-station coordinates from the supplied table."""

    number: int
    initial_energy_j: float
    base_station_x_m: float = 50.0
    base_station_y_m: float = 200.0
    duplicate_of: int | None = None

    @property
    def cache_key(self) -> tuple[float, float, float]:
        return self.initial_energy_j, self.base_station_x_m, self.base_station_y_m

    def apply_to(self, base_config: SimulationConfig) -> SimulationConfig:
        """Return a validated configuration with this scenario's settings."""
        config = replace(
            base_config,
            initial_energy_j=self.initial_energy_j,
            base_station_x_m=self.base_station_x_m,
            base_station_y_m=self.base_station_y_m,
        )
        config.validate()
        return config

    def as_row(self) -> dict[str, Any]:
        return {
            "scenario_id": self.number,
            "initial_energy_j": self.initial_energy_j,
            "base_station_x_m": self.base_station_x_m,
            "base_station_y_m": self.base_station_y_m,
            "duplicate_of": self.duplicate_of or "",
        }


SCENARIOS = (
    Scenario(1, 1.0),
    Scenario(2, 1.5),
    Scenario(3, 2.0),
    Scenario(4, 2.0, base_station_y_m=150.0),
    Scenario(5, 2.0, base_station_y_m=100.0),
    Scenario(6, 2.0, duplicate_of=3),
)

SUMMARY_METRICS = (
    "FND_round",
    "HND_round",
    "LND_round",
    "total_transmissions",
    "network_energy_consumed_j",
    "mean_energy_consumed_per_round_j",
    "final_residual_energy_j",
    "mean_cluster_heads_per_round",
    "held_readings",
    "TSR",
    "PDR",
    "coverage_at_FND",
    "coverage_at_HND",
    "coverage_at_LND",
)

PAIRED_METRICS = (
    "FND_round",
    "HND_round",
    "LND_round",
    "total_transmissions",
    "network_energy_consumed_j",
    "mean_energy_consumed_per_round_j",
    "coverage_at_FND",
    "coverage_at_HND",
    "coverage_at_LND",
    "TSR",
    "PDR",
)

CHECKPOINT_METRICS = (
    "transmissions_at_checkpoint",
    "energy_consumed_at_checkpoint_j",
    "alive_nodes_at_checkpoint",
    "alive_nodes_at_end",
)


class ScenarioExperimentRunner:
    """Run each unique configuration once, retaining all six scenario labels."""

    def __init__(
        self,
        base_config: SimulationConfig,
        output_dir: Path,
        protocols: tuple[Protocol, ...] | None = None,
        *,
        comparison_round: int | None = None,
    ) -> None:
        self.base_config = base_config
        self.output_dir = output_dir
        self.protocols = protocols or (LeachProtocol(), AtreenProposedProtocol())
        if (
            comparison_round is not None
            and not 1 <= comparison_round <= base_config.max_rounds
        ):
            raise ValueError("comparison_round must be within the simulation")
        self.comparison_round = comparison_round
        self.checkpoint_metrics = (
            CHECKPOINT_METRICS if comparison_round is not None else ()
        )

    def run_and_save(self) -> list[dict[str, Any]]:
        from wsn_sim.scenario_charts import ScenarioComparisonVisualizer

        self.output_dir.mkdir(parents=True, exist_ok=True)
        summary_cache: dict[tuple[float, float, float], list[dict[str, Any]]] = {}
        all_rows: list[dict[str, Any]] = []
        unique_runs = 0
        baseline_configuration_reused = False

        for scenario in SCENARIOS:
            run_rows = summary_cache.get(scenario.cache_key)
            reused_baseline = False
            if (
                run_rows is None
                and scenario.number == 3
                and self.comparison_round is None
            ):
                run_rows = self._load_compatible_baseline(scenario)
                if run_rows:
                    reused_baseline = True
                    baseline_configuration_reused = True
                    print("Scenario 3: memakai hasil baseline yang parameternya cocok.")
            if run_rows is None:
                run_rows = self._run_scenario(scenario)
                unique_runs += 1
            elif not reused_baseline:
                print(
                    f"Scenario {scenario.number}: konfigurasi identik, hasil digunakan ulang."
                )
            summary_cache[scenario.cache_key] = run_rows

            for row in run_rows:
                all_rows.append(
                    {
                        **row,
                        "scenario_id": scenario.number,
                        "scenario_initial_energy_j": scenario.initial_energy_j,
                        "scenario_base_station_x_m": scenario.base_station_x_m,
                        "scenario_base_station_y_m": scenario.base_station_y_m,
                        "scenario_duplicate_of": scenario.duplicate_of or "",
                    }
                )

        config_path = self.output_dir / "scenario_definitions.csv"
        write_csv(
            config_path,
            list(SCENARIOS[0].as_row().keys()),
            [s.as_row() for s in SCENARIOS],
        )
        run_fields = [
            "scenario_id",
            "scenario_initial_energy_j",
            "scenario_base_station_x_m",
            "scenario_base_station_y_m",
            "scenario_duplicate_of",
            "protocol",
            "run",
            "seed",
            *SUMMARY_METRICS,
            *self.checkpoint_metrics,
            "final_round",
        ]
        write_csv(self.output_dir / "scenario_runs.csv", run_fields, all_rows)
        aggregate_rows = self._aggregate(
            all_rows, SUMMARY_METRICS + self.checkpoint_metrics
        )
        write_csv(
            self.output_dir / "scenario_summary.csv",
            [
                "scenario_id",
                "initial_energy_j",
                "base_station_x_m",
                "base_station_y_m",
                "protocol",
                "metric",
                "mean",
                "sample_sd",
                "min",
                "max",
                "runs_with_value",
            ],
            aggregate_rows,
        )
        if {"LEACH", "ATREEN+Usulan"} <= {protocol.name for protocol in self.protocols}:
            paired_rows = self._paired_comparison(all_rows)
            write_csv(
                self.output_dir / "scenario_paired_comparison.csv",
                [
                    "scenario_id",
                    "metric",
                    "paired_n",
                    "mean_proposed_minus_leach",
                    "sample_sd_difference",
                    "percent_change_vs_leach_mean",
                ],
                paired_rows,
            )
        if len(self.protocols) > 2 or self.comparison_round is not None:
            self._save_pairwise_comparisons(all_rows)

        scenario_records = [
            {
                "scenario_id": scenario.number,
                "initial_energy_j": scenario.initial_energy_j,
                "base_station_x_m": scenario.base_station_x_m,
                "base_station_y_m": scenario.base_station_y_m,
                "duplicate_of": scenario.duplicate_of,
            }
            for scenario in SCENARIOS
        ]
        ScenarioComparisonVisualizer(self.base_config, self.comparison_round).render(
            self.output_dir / "charts", aggregate_rows, scenario_records
        )
        seeds = list(
            range(
                self.base_config.seed,
                self.base_config.seed + self.base_config.repetitions,
            )
        )
        for bs_x, bs_y in sorted(
            {(s.base_station_x_m, s.base_station_y_m) for s in SCENARIOS}
        ):
            topology_config = replace(
                self.base_config,
                base_station_x_m=bs_x,
                base_station_y_m=bs_y,
            )
            folder = self.output_dir / "topologies" / f"bs_{bs_x:g}_{bs_y:g}"
            TopologyVisualizer(topology_config).render_all(folder, seeds)

        scenario_config = asdict(self.base_config)
        scenario_config["scenarios"] = scenario_records
        scenario_config["comparison_protocols"] = [p.name for p in self.protocols]
        scenario_config["new_configurations_simulated"] = unique_runs
        scenario_config["total_unique_configurations"] = len(
            {scenario.cache_key for scenario in SCENARIOS}
        )
        scenario_config["baseline_configuration_reused"] = baseline_configuration_reused
        if self.comparison_round is not None:
            scenario_config["comparison_round"] = self.comparison_round
        (self.output_dir / "scenario_config.json").write_text(
            json.dumps(scenario_config, indent=2), encoding="utf-8"
        )
        return aggregate_rows

    def _run_scenario(self, scenario: Scenario) -> list[dict[str, Any]]:
        config = scenario.apply_to(self.base_config)
        print(
            f"Scenario {scenario.number}: E0={scenario.initial_energy_j:g} J, "
            f"BS=({scenario.base_station_x_m:g},{scenario.base_station_y_m:g}) m; "
            f"{config.repetitions} seed berpasangan."
        )
        run_seed = partial(
            self._run_seed, config, self.protocols, self.comparison_round
        )
        run_indices = range(config.repetitions)
        if len(self.protocols) <= 2 and self.comparison_round is None:
            return [row for index in run_indices for row in run_seed(index)]
        workers = min(6, config.repetitions, os.cpu_count() or 1)
        with ProcessPoolExecutor(max_workers=workers) as pool:
            return [
                row
                for seed_rows in pool.map(run_seed, run_indices)
                for row in seed_rows
            ]

    @staticmethod
    def _run_seed(
        config: SimulationConfig,
        protocols: tuple[Protocol, ...],
        comparison_round: int | None,
        run_index: int,
    ) -> list[dict[str, object]]:
        seed = config.seed + run_index
        summaries = []
        for protocol in protocols:
            result = WSNSimulation(config, protocol).run(seed)
            summary = result.summary
            if comparison_round is not None:
                last = result.trajectory[-1]
                checkpoint = result.trajectory[
                    min(comparison_round, len(result.trajectory)) - 1
                ]
                initial_energy = config.node_count * config.initial_energy_j
                summary.update(
                    transmissions_at_checkpoint=checkpoint["cumulative_transmissions"],
                    energy_consumed_at_checkpoint_j=initial_energy
                    - checkpoint["residual_energy_j"],
                    alive_nodes_at_checkpoint=checkpoint["alive_nodes"],
                    alive_nodes_at_end=last["alive_nodes"],
                )
            summary["run"] = run_index + 1
            summaries.append(summary)
        return summaries

    def _load_compatible_baseline(
        self, scenario: Scenario
    ) -> list[dict[str, Any]] | None:
        results_dir = self.output_dir.parent
        summary_path = results_dir / "per_run_summary.csv"
        config_path = results_dir / "config_used.json"
        if not summary_path.exists() or not config_path.exists():
            return None
        raw = json.loads(config_path.read_text(encoding="utf-8"))
        config_fields = {item.name for item in fields(SimulationConfig)}
        stored_values = {key: raw[key] for key in config_fields if key in raw}
        if "weights" in stored_values:
            stored_values["weights"] = tuple(stored_values["weights"])
        try:
            stored_config = SimulationConfig(**stored_values)
        except TypeError:
            return None
        requested_config = scenario.apply_to(self.base_config)
        if stored_config != requested_config:
            return None
        with summary_path.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        expected_seeds = set(
            range(
                self.base_config.seed,
                self.base_config.seed + self.base_config.repetitions,
            )
        )
        try:
            observed = {(row["protocol"], int(row["seed"])) for row in rows}
        except (KeyError, ValueError):
            return None
        expected = {
            (protocol.name, seed)
            for protocol in self.protocols
            for seed in expected_seeds
        }
        if len(rows) != len(expected) or observed != expected:
            return None
        return rows

    @staticmethod
    def _aggregate(
        rows: list[dict[str, Any]], metrics: tuple[str, ...] = SUMMARY_METRICS
    ) -> list[dict[str, Any]]:
        output = []
        for scenario_id in sorted({int(row["scenario_id"]) for row in rows}):
            scenario_runs = [
                row for row in rows if int(row["scenario_id"]) == scenario_id
            ]
            for protocol in sorted({str(row["protocol"]) for row in scenario_runs}):
                protocol_runs = [
                    row for row in scenario_runs if row["protocol"] == protocol
                ]
                first = protocol_runs[0]
                for metric in metrics:
                    values = [
                        float(row[metric])
                        for row in protocol_runs
                        if row.get(metric) not in (None, "")
                    ]
                    mean, sd = mean_and_sd(values) if values else ("", "")
                    output.append(
                        {
                            "scenario_id": scenario_id,
                            "initial_energy_j": first["scenario_initial_energy_j"],
                            "base_station_x_m": first["scenario_base_station_x_m"],
                            "base_station_y_m": first["scenario_base_station_y_m"],
                            "protocol": protocol,
                            "metric": metric,
                            "mean": mean,
                            "sample_sd": sd,
                            "min": min(values) if values else "",
                            "max": max(values) if values else "",
                            "runs_with_value": len(values),
                        }
                    )
        return output

    def _save_pairwise_comparisons(self, rows: list[dict[str, Any]]) -> None:
        comparisons = []
        for baseline, compared in combinations(self.protocols, 2):
            for row in self._paired_comparison(
                rows,
                baseline.name,
                compared.name,
                PAIRED_METRICS + self.checkpoint_metrics,
            ):
                comparisons.append(
                    {
                        "baseline_protocol": baseline.name,
                        "compared_protocol": compared.name,
                        "scenario_id": row["scenario_id"],
                        "metric": row["metric"],
                        "paired_n": row["paired_n"],
                        "mean_compared_minus_baseline": row[
                            "mean_proposed_minus_leach"
                        ],
                        "sample_sd_difference": row["sample_sd_difference"],
                        "percent_change_vs_baseline_mean": row[
                            "percent_change_vs_leach_mean"
                        ],
                    }
                )
        write_csv(
            self.output_dir / "scenario_pairwise.csv",
            list(comparisons[0]),
            comparisons,
        )

    @staticmethod
    def _paired_comparison(
        rows: list[dict[str, Any]],
        baseline_name: str = "LEACH",
        compared_name: str = "ATREEN+Usulan",
        metrics: tuple[str, ...] = PAIRED_METRICS,
    ) -> list[dict[str, Any]]:
        output = []
        for scenario_id in sorted({int(row["scenario_id"]) for row in rows}):
            scenario_rows = [
                row for row in rows if int(row["scenario_id"]) == scenario_id
            ]
            by_run = {
                (str(row["protocol"]), int(row["seed"])): row for row in scenario_rows
            }
            run_ids = sorted({run for _, run in by_run})
            for metric in metrics:
                differences = []
                baseline_values = []
                for run_id in run_ids:
                    baseline = by_run.get((baseline_name, run_id))
                    proposed = by_run.get((compared_name, run_id))
                    if not baseline or not proposed:
                        continue
                    if baseline.get(metric) in (None, "") or proposed.get(metric) in (
                        None,
                        "",
                    ):
                        continue
                    baseline_value = float(baseline[metric])
                    baseline_values.append(baseline_value)
                    differences.append(float(proposed[metric]) - baseline_value)
                mean_diff, sd_diff = (
                    mean_and_sd(differences) if differences else ("", "")
                )
                baseline_mean = (
                    sum(baseline_values) / len(baseline_values)
                    if baseline_values
                    else 0.0
                )
                output.append(
                    {
                        "scenario_id": scenario_id,
                        "metric": metric,
                        "paired_n": len(differences),
                        "mean_proposed_minus_leach": mean_diff,
                        "sample_sd_difference": sd_diff,
                        "percent_change_vs_leach_mean": (
                            100.0 * mean_diff / baseline_mean if baseline_mean else ""
                        ),
                    }
                )
        return output
