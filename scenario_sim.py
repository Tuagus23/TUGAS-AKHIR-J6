#!/usr/bin/env python3
"""Run the proposal's initial-energy and base-station-position scenarios."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from wsn_sim.config import SimulationConfig
from wsn_sim.paper_comparison import save_atreen_chart, save_paper_comparison
from wsn_sim.protocols import (
    AtreenProposedProtocol,
    AtreenProtocol,
    comparison_protocols,
)
from wsn_sim.scenario_experiment import ScenarioExperimentRunner


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compare WSN protocols across the six supplied scenarios."
    )
    parser.add_argument(
        "--runs", type=int, default=30, help="paired Monte Carlo repetitions"
    )
    parser.add_argument(
        "--max-rounds", type=int, default=6000, help="maximum rounds per run"
    )
    parser.add_argument("--seed", type=int, default=2026, help="base random seed")
    parser.add_argument(
        "--p-opt", type=float, default=0.05, help="target cluster-head probability"
    )
    parser.add_argument(
        "--epsilon-mp-pj",
        type=float,
        default=None,
        help="optional multipath coefficient in pJ/(bit m^4)",
    )
    comparison = parser.add_mutually_exclusive_group()
    comparison.add_argument(
        "--compare-all", action="store_true", help="include DEEC and PEGASIS"
    )
    comparison.add_argument(
        "--compare-layer2",
        action="store_true",
        help="compare ATREEN with and without SAW",
    )
    comparison.add_argument(
        "--compare-paper",
        action="store_true",
        help="run all five protocols with the reconstructed ATREEN method",
    )
    parser.add_argument(
        "--charts-only",
        action="store_true",
        help="redraw charts from the saved results",
    )
    parser.add_argument("--output-dir", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_name = "protocol_comparison" if args.compare_all else "scenarios"
    if args.compare_layer2:
        output_name = "atreen_layer2"
    if args.compare_paper:
        output_name = "paper_comparison"
    output_dir = args.output_dir or Path(__file__).parent / "results" / output_name
    if args.charts_only:
        from wsn_sim.scenario_charts import ScenarioComparisonVisualizer

        paths = ScenarioComparisonVisualizer.render_saved(output_dir)
        if args.compare_paper:
            with (output_dir / "paper_comparison.csv").open(
                encoding="utf-8-sig", newline=""
            ) as handle:
                comparison_rows = list(csv.DictReader(handle))
            chart = output_dir / "charts" / "atreen_vs_paper.svg"
            save_atreen_chart(chart, comparison_rows)
            paths.append(chart)
        print(f"Redrew {len(paths)} charts in {output_dir.resolve() / 'charts'}")
        return

    epsilon_mp = args.epsilon_mp_pj * 1e-12 if args.epsilon_mp_pj is not None else None
    if args.compare_paper and epsilon_mp is None:
        epsilon_mp = SimulationConfig.atreen_epsilon_mp_j_per_bit_m4
    config = SimulationConfig(
        p_opt=args.p_opt,
        max_rounds=args.max_rounds,
        repetitions=args.runs,
        seed=args.seed,
        multipath_j_per_bit_m4=epsilon_mp,
        atreen_epsilon_mp_j_per_bit_m4=epsilon_mp or 0.0013e-12,
        atreen_paper_method=args.compare_paper,
    )
    config.validate()
    protocols = comparison_protocols() if args.compare_all else None
    comparison_round = None
    if args.compare_layer2:
        protocols = (AtreenProtocol(), AtreenProposedProtocol())
        comparison_round = min(1000, config.max_rounds)
    if args.compare_paper:
        leach, deec, pegasis, proposed = comparison_protocols()
        protocols = (leach, deec, pegasis, AtreenProtocol(), proposed)
        comparison_round = min(1000, config.max_rounds)
    summary = ScenarioExperimentRunner(
        config, output_dir, protocols, comparison_round=comparison_round
    ).run_and_save()
    if args.compare_paper:
        save_paper_comparison(output_dir, summary)
    print(f"\nScenario results written to: {output_dir.resolve()}")


if __name__ == "__main__":
    main()
