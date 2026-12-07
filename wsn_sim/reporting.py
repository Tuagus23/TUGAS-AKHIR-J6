"""CSV and aggregate-statistic helpers for simulation results."""

from __future__ import annotations

import csv
import statistics
from pathlib import Path
from typing import Any

from wsn_sim.models import RunResult


def mean_and_sd(values: list[float]) -> tuple[float, float]:
    if not values:
        return float("nan"), float("nan")
    return statistics.mean(values), statistics.stdev(values) if len(values) > 1 else 0.0


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def aggregate_round_metrics(
    runs: list[RunResult], max_rounds: int
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for round_number in range(1, max_rounds + 1):
        alive: list[float] = []
        energy: list[float] = []
        transmissions: list[float] = []
        energy_consumed: list[float] = []
        for result in runs:
            if round_number <= len(result.trajectory):
                point = result.trajectory[round_number - 1]
                alive.append(float(point["alive_nodes"]))
                energy.append(float(point["residual_energy_j"]))
                transmissions.append(float(point["cumulative_transmissions"]))
                energy_consumed.append(float(point["round_energy_consumed_j"]))
            elif result.completed:
                alive.append(0.0)
                energy.append(0.0)
                transmissions.append(float(result.summary["total_transmissions"]))
                energy_consumed.append(0.0)
        if not alive:
            break

        alive_mean, alive_sd = mean_and_sd(alive)
        energy_mean, energy_sd = mean_and_sd(energy)
        tx_mean, tx_sd = mean_and_sd(transmissions)
        consumed_mean, consumed_sd = mean_and_sd(energy_consumed)
        rows.append(
            {
                "protocol": runs[0].summary["protocol"],
                "round": round_number,
                "runs_in_mean": len(alive),
                "alive_nodes_mean": alive_mean,
                "alive_nodes_sd": alive_sd,
                "residual_energy_j_mean": energy_mean,
                "residual_energy_j_sd": energy_sd,
                "round_energy_consumed_j_mean": consumed_mean,
                "round_energy_consumed_j_sd": consumed_sd,
                "cumulative_transmissions_mean": tx_mean,
                "cumulative_transmissions_sd": tx_sd,
            }
        )
    return rows


def write_aggregate_summary(
    path: Path, summaries: list[dict[str, object]]
) -> list[dict[str, Any]]:
    metrics = [
        ("FND_round", "round"),
        ("HND_round", "round"),
        ("LND_round", "round"),
        ("total_transmissions", "packets"),
        ("network_energy_consumed_j", "J"),
        ("mean_energy_consumed_per_round_j", "J/round"),
        ("final_residual_energy_j", "J"),
        ("mean_cluster_heads_per_round", "nodes/round"),
        ("held_readings", "readings"),
        ("TSR", "ratio"),
        ("PDR", "ratio"),
        ("coverage_at_FND", "ratio"),
        ("coverage_at_HND", "ratio"),
        ("coverage_at_LND", "ratio"),
    ]
    rows: list[dict[str, Any]] = []
    for protocol in sorted({str(row["protocol"]) for row in summaries}):
        protocol_runs = [row for row in summaries if row["protocol"] == protocol]
        for metric, unit in metrics:
            values = [
                float(row[metric])
                for row in protocol_runs
                if row.get(metric) is not None
            ]
            average, sd = mean_and_sd(values)
            rows.append(
                {
                    "protocol": protocol,
                    "metric": metric,
                    "mean": average,
                    "sample_sd": sd,
                    "min": min(values) if values else "",
                    "max": max(values) if values else "",
                    "runs_with_value": len(values),
                    "unit": unit,
                }
            )
    write_csv(
        path,
        [
            "protocol",
            "metric",
            "mean",
            "sample_sd",
            "min",
            "max",
            "runs_with_value",
            "unit",
        ],
        rows,
    )
    return rows


def write_paired_comparison(path: Path, summaries: list[dict[str, object]]) -> None:
    by_protocol_run = {
        (str(row["protocol"]), int(row["run"])): row for row in summaries
    }
    metrics = (
        "FND_round",
        "HND_round",
        "LND_round",
        "total_transmissions",
        "mean_energy_consumed_per_round_j",
        "coverage_at_FND",
        "coverage_at_HND",
        "TSR",
        "PDR",
    )
    rows: list[dict[str, Any]] = []
    run_ids = sorted({run for _, run in by_protocol_run})
    for metric in metrics:
        differences: list[float] = []
        leach_values: list[float] = []
        for run_id in run_ids:
            baseline = by_protocol_run.get(("LEACH", run_id))
            proposed = by_protocol_run.get(("ATREEN+Usulan", run_id))
            if baseline is None or proposed is None:
                continue
            baseline_value = baseline.get(metric)
            proposed_value = proposed.get(metric)
            if baseline_value is None or proposed_value is None:
                continue
            leach_values.append(float(baseline_value))
            differences.append(float(proposed_value) - float(baseline_value))
        difference_mean, difference_sd = mean_and_sd(differences)
        leach_mean = statistics.mean(leach_values) if leach_values else float("nan")
        rows.append(
            {
                "metric": metric,
                "paired_n": len(differences),
                "mean_proposed_minus_leach": difference_mean,
                "sample_sd_difference": difference_sd,
                "percent_change_vs_leach_mean": (
                    100.0 * difference_mean / leach_mean
                    if leach_values and leach_mean != 0
                    else ""
                ),
            }
        )
    write_csv(
        path,
        [
            "metric",
            "paired_n",
            "mean_proposed_minus_leach",
            "sample_sd_difference",
            "percent_change_vs_leach_mean",
        ],
        rows,
    )
