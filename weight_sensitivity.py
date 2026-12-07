"""Run the proposal's five SAW weight combinations on paired seeds."""

from __future__ import annotations

import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

from wsn_sim.config import SimulationConfig
from wsn_sim.protocols import AtreenProposedProtocol
from wsn_sim.reporting import mean_and_sd, write_csv
from wsn_sim.simulation import WSNSimulation


@dataclass(frozen=True)
class WeightCase:
    code: str
    label: str
    weights: tuple[float, float, float]


class WeightSensitivityExperiment:
    """Vary just the SAW weights and summarize each candidate."""

    CASES = (
        WeightCase("B1", "Energi", (0.60, 0.20, 0.20)),
        WeightCase("B2", "Data", (0.20, 0.60, 0.20)),
        WeightCase("B3", "Jarak", (0.20, 0.20, 0.60)),
        WeightCase("B4", "Baseline", (0.40, 0.40, 0.20)),
        WeightCase("B5", "Alternatif", (0.40, 0.30, 0.30)),
    )
    COMPARISON_ROUND = 2000
    METRICS = (
        "FND_round",
        "HND_round",
        "LND_round",
        "FND_capped_round",
        "HND_capped_round",
        "LND_capped_round",
        "total_transmissions",
        "network_energy_consumed_j",
        "mean_energy_consumed_per_round_j",
        "coverage_at_FND",
        "coverage_at_HND",
        "coverage_at_LND",
        "TSR",
        "PDR",
        "transmissions_at_comparison_round",
        "energy_consumed_at_comparison_round_j",
        "alive_nodes_at_comparison_round",
    )

    def __init__(self, config: SimulationConfig, output_dir: Path) -> None:
        config.validate()
        if config.max_rounds < self.COMPARISON_ROUND:
            raise ValueError("max_rounds must include the common comparison round")
        self.config = config
        self.output_dir = output_dir

    def run(self) -> None:
        rows = []
        workers = min(6, os.cpu_count() or 1)
        seeds = range(self.config.seed, self.config.seed + self.config.repetitions)
        with ProcessPoolExecutor(max_workers=workers) as pool:
            pending = {}
            for case in self.CASES:
                config = replace(self.config, weights=case.weights)
                config.validate()
                pending[case] = [
                    pool.submit(self._simulate, config, seed) for seed in seeds
                ]
            for case, futures in pending.items():
                for run, future in enumerate(futures, start=1):
                    rows.append(
                        {
                            "case": case.code,
                            "label": case.label,
                            "w_energy": case.weights[0],
                            "w_data": case.weights[1],
                            "w_distance": case.weights[2],
                            **future.result(),
                            "run": run,
                        }
                    )
                print(f"{case.code} selesai: {len(futures)} seed", flush=True)
        self._save(rows)

    @classmethod
    def _simulate(cls, config: SimulationConfig, seed: int) -> dict[str, Any]:
        result = WSNSimulation(config, AtreenProposedProtocol()).run(seed)
        sample = result.trajectory[
            min(cls.COMPARISON_ROUND, len(result.trajectory)) - 1
        ]
        initial_energy = config.node_count * config.initial_energy_j
        return {
            **result.summary,
            **{
                f"{stage}_capped_round": (
                    result.summary[f"{stage}_round"] or config.max_rounds
                )
                for stage in ("FND", "HND", "LND")
            },
            "transmissions_at_comparison_round": sample["cumulative_transmissions"],
            "energy_consumed_at_comparison_round_j": (
                initial_energy - sample["residual_energy_j"]
            ),
            "alive_nodes_at_comparison_round": sample["alive_nodes"],
        }

    def _save(self, rows: list[dict[str, Any]]) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        write_csv(self.output_dir / "per_seed.csv", list(rows[0]), rows)
        summary = []
        for case in self.CASES:
            runs = [row for row in rows if row["case"] == case.code]
            for metric in self.METRICS:
                values = [float(row[metric]) for row in runs if row[metric] is not None]
                average, sd = mean_and_sd(values) if values else ("", "")
                summary.append(
                    {
                        "case": case.code,
                        "label": case.label,
                        "metric": metric,
                        "mean": average,
                        "sample_sd": sd,
                        "runs_with_value": len(values),
                        "total_runs": len(runs),
                    }
                )
        write_csv(self.output_dir / "summary.csv", list(summary[0]), summary)
        metadata = {
            "config": asdict(self.config),
            "comparison_round": self.COMPARISON_ROUND,
            "weight_order": ["energy", "data_change", "distance"],
            "cases": [asdict(case) for case in self.CASES],
        }
        (self.output_dir / "config.json").write_text(
            json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    config = replace(SimulationConfig(), threshold_t0=0.50, threshold_alpha=0.20)
    output_dir = Path(__file__).parent / "results" / "saw_weights"
    WeightSensitivityExperiment(config, output_dir).run()
