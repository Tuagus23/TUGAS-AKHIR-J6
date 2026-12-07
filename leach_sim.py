#!/usr/bin/env python3
"""Command-line entry point for the LEACH vs ATREEN+Usulan experiment."""

from __future__ import annotations

import argparse
from pathlib import Path

from wsn_sim.config import SimulationConfig
from wsn_sim.experiment import ExperimentRunner


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compare LEACH with the proposal's ATREEN+SAW mechanism."
    )
    parser.add_argument("--runs", type=int, default=30, help="Monte Carlo repetitions")
    parser.add_argument(
        "--max-rounds", type=int, default=6000, help="maximum rounds per run"
    )
    parser.add_argument("--seed", type=int, default=2026, help="base random seed")
    parser.add_argument(
        "--p-opt",
        type=float,
        default=0.05,
        help="target CH probability; omitted by the proposal",
    )
    parser.add_argument(
        "--epsilon-mp-pj",
        type=float,
        default=None,
        help="optional radio multipath coefficient in pJ/(bit m^4)",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path(__file__).parent / "results"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    epsilon_mp = args.epsilon_mp_pj * 1e-12 if args.epsilon_mp_pj is not None else None
    config = SimulationConfig(
        p_opt=args.p_opt,
        max_rounds=args.max_rounds,
        repetitions=args.runs,
        seed=args.seed,
        multipath_j_per_bit_m4=epsilon_mp,
        atreen_epsilon_mp_j_per_bit_m4=epsilon_mp or 0.0013e-12,
    )
    config.validate()

    experiment = ExperimentRunner(config)
    experiment.run()
    experiment.save(args.output_dir)
    experiment.print_summary()
    print(f"\nResults written to: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
