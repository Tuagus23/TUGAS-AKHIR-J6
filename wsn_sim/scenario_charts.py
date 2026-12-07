"""Standalone comparison figures for the scenario experiment."""

from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any, ClassVar

import matplotlib as mpl
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, MaxNLocator

from wsn_sim.config import SimulationConfig


@dataclass(frozen=True)
class Chart:
    filename: str
    title: str
    panels: tuple[tuple[str, str], ...]
    unit: str
    note: str
    percent: bool = False


class ScenarioComparisonVisualizer:
    """Produce separate charts using one layout and color per protocol."""

    COLORS: ClassVar[dict[str, str]] = {
        "LEACH": "#246395",
        "DEEC": "#128070",
        "PEGASIS": "#7350A1",
        "ATREEN": "#536B68",
        "ATREEN+Usulan": "#BC521C",
    }
    INK = "#162439"
    MUTED = "#4A5B70"

    def __init__(
        self, config: SimulationConfig, comparison_round: int | None = None
    ) -> None:
        self.config = config
        self.comparison_round = comparison_round

    @classmethod
    def render_saved(cls, results_dir: Path) -> list[Path]:
        """Rebuild figures from the published metadata and aggregate CSV."""
        metadata = json.loads(
            (results_dir / "scenario_config.json").read_text(encoding="utf-8")
        )
        config = SimulationConfig(
            **{f.name: metadata[f.name] for f in fields(SimulationConfig) if f.name in metadata}
        )
        with (results_dir / "scenario_summary.csv").open(
            encoding="utf-8-sig", newline=""
        ) as file:
            rows = list(csv.DictReader(file))
        return cls(config, metadata.get("comparison_round")).render(
            results_dir / "charts", rows, metadata["scenarios"]
        )

    def render(
        self,
        output_dir: Path,
        rows: list[dict[str, Any]],
        scenarios: list[dict[str, Any]],
    ) -> list[Path]:
        output_dir.mkdir(parents=True, exist_ok=True)
        data = {
            (int(row["scenario_id"]), str(row["protocol"]), str(row["metric"])): row
            for row in rows
        }
        present = {key[1] for key in data}
        protocols = [name for name in self.COLORS if name in present]
        protocols.extend(sorted(present - self.COLORS.keys()))
        paths = []
        with mpl.rc_context(
            {
                "font.family": "DejaVu Sans",
                "font.size": 10,
                "text.color": self.INK,
                "axes.labelcolor": self.INK,
                "xtick.color": self.INK,
                "ytick.color": self.MUTED,
                "figure.facecolor": "#FFFFFF",
                "svg.hashsalt": "wsn-scenarios",
            }
        ):
            for chart in self._charts():
                figure = self._figure(chart, data, scenarios, protocols)
                path = output_dir / f"{chart.filename}.svg"
                figure.savefig(
                    path,
                    metadata={
                        "Title": chart.title,
                        "Description": chart.note,
                        "Date": None,
                    },
                )
                svg = path.read_text(encoding="utf-8")
                path.write_text(
                    "\n".join(line.rstrip() for line in svg.splitlines()) + "\n",
                    encoding="utf-8",
                    newline="\n",
                )
                paths.append(path)
        return paths

    def _charts(self) -> tuple[Chart, ...]:
        charts = (
            Chart(
                "lifetime_by_scenario",
                "Masa hidup jaringan",
                (
                    ("FND · node pertama mati", "FND_round"),
                    ("HND · separuh node mati", "HND_round"),
                    ("LND · seluruh node mati", "LND_round"),
                ),
                "Ronde",
                f"Skala ronde sama pada ketiga panel. Garis putus menandai batas {self.config.max_rounds:,} ronde.".replace(
                    ",", "."
                ),
            ),
            Chart(
                "transmissions_by_scenario",
                "Total transmisi",
                (("", "total_transmissions"),),
                "Paket",
                "Pengiriman data antarnode ditambah pengiriman ke base station.",
            ),
            Chart(
                "energy_by_scenario",
                "Konsumsi energi total",
                (("", "network_energy_consumed_j"),),
                "Energi (J)",
                "Konsumsi hingga akhir tiap run. Saat semua baterai habis, totalnya sama dengan energi awal jaringan.",
            ),
            Chart(
                "pdr_by_scenario",
                "Packet Delivery Ratio (PDR)",
                (("", "PDR"),),
                "Paket diterima (%)",
                "Kanal simulasi ideal. Semua paket yang dikirim dihitung sebagai paket yang berhasil diterima.",
                percent=True,
            ),
            Chart(
                "coverage_by_scenario",
                "Cakupan area jaringan",
                (
                    ("Saat FND", "coverage_at_FND"),
                    ("Saat HND", "coverage_at_HND"),
                    ("Saat LND", "coverage_at_LND"),
                ),
                "Area tercakup (%)",
                f"Area terjangkau node hidup. Radius sensing {self.config.sensing_radius_m:g} m, grid {self.config.coverage_grid_step_m:g} m.",
                percent=True,
            ),
            Chart(
                "tsr_by_scenario",
                "Transmission Sending Ratio (TSR)",
                (("", "TSR"),),
                "Data dipilih (%)",
                "Persentase bacaan node hidup yang dipilih untuk dikirim, termasuk bacaan pemimpin.",
                percent=True,
            ),
        )
        if self.comparison_round is None:
            return charts
        checkpoint = self._number(self.comparison_round)
        return charts + (
            Chart(
                "transmissions_at_checkpoint",
                f"Transmisi hingga ronde {checkpoint}",
                (("", "transmissions_at_checkpoint"),),
                "Paket",
                "Pengiriman data antarnode dan ke base station pada durasi yang sama.",
            ),
            Chart(
                "energy_at_checkpoint",
                f"Konsumsi energi hingga ronde {checkpoint}",
                (("", "energy_consumed_at_checkpoint_j"),),
                "Energi (J)",
                "Energi yang sudah terpakai pada durasi yang sama.",
            ),
        )

    def _figure(
        self,
        chart: Chart,
        data: dict[tuple[int, str, str], dict[str, Any]],
        scenarios: list[dict[str, Any]],
        protocols: list[str],
    ) -> Figure:
        panel_count = len(chart.panels)
        figure = Figure(figsize=(13.4, 9.8 if panel_count > 1 else 5.8))
        axes = figure.subplots(panel_count, 1, sharex=True, squeeze=False)[:, 0]
        figure.subplots_adjust(
            left=0.096,
            right=0.976,
            top=0.81 if panel_count > 1 else 0.74,
            bottom=0.18 if panel_count > 1 else 0.28,
            hspace=0.46,
        )
        figure.text(0.07, 0.95, chart.title, fontsize=25, weight="bold", va="top")
        figure.text(
            0.07,
            0.902 if panel_count > 1 else 0.87,
            f"{self.config.repetitions} seed berpasangan per skenario · Rata-rata ± 1 simpangan baku",
            fontsize=11,
            color=self.MUTED,
            va="top",
        )
        figure.legend(
            handles=[
                Patch(facecolor=self._color(name), label=name) for name in protocols
            ],
            loc="upper left",
            bbox_to_anchor=(0.064, 0.872 if panel_count > 1 else 0.815),
            ncols=len(protocols),
            frameon=False,
            handlelength=1.5,
            columnspacing=2.2,
        )

        is_lifetime = chart.filename == "lifetime_by_scenario"
        scale = 100 if chart.percent else 1
        observed = [
            (float(row["mean"]) + float(row["sample_sd"])) * scale
            for (scenario, protocol, metric), row in data.items()
            if metric in {key for _, key in chart.panels} and self._has_value(row)
        ]
        reference = (
            100 if chart.percent else self.config.max_rounds if is_lifetime else 0
        )
        top = max([reference, 1, *observed]) * 1.15
        has_nr = partial = False
        for ax, (heading, metric) in zip(axes, chart.panels, strict=True):
            status = self._draw_panel(
                ax, chart, data, scenarios, protocols, metric, top
            )
            has_nr |= status[0]
            partial |= status[1]
            if heading:
                ax.set_title(heading, loc="left", fontsize=13, fontweight="bold", pad=9)
            if is_lifetime:
                ax.axhline(
                    reference, color="#738398", linewidth=1, linestyle=(0, (4, 3))
                )
        axes[-1].set_xticks(
            range(len(scenarios)), [self._scenario_label(s) for s in scenarios]
        )
        axes[-1].tick_params(axis="x", pad=11)
        duplicate_labels = ", ".join(
            f"S{s['scenario_id']} mengikuti S{s['duplicate_of']}"
            for s in scenarios
            if s.get("duplicate_of")
        )
        notes = [chart.note]
        status_notes = [duplicate_labels] if duplicate_labels else []
        if has_nr:
            status_notes.append("NR = belum tercapai hingga batas ronde")
        if partial:
            status_notes.append("n = jumlah seed yang mencapai milestone")
        if status_notes:
            notes.append(" · ".join(status_notes) + ".")
        figure.text(
            0.07, 0.038, "\n".join(notes), fontsize=9.5, color=self.MUTED, va="bottom"
        )
        return figure

    def _draw_panel(
        self,
        ax: Axes,
        chart: Chart,
        data: dict[tuple[int, str, str], dict[str, Any]],
        scenarios: list[dict[str, Any]],
        protocols: list[str],
        metric: str,
        top: float,
    ) -> tuple[bool, bool]:
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#9FADBD")
        ax.grid(axis="y", color="#DCE4EE", linewidth=0.8)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
        ax.set_ylabel(chart.unit, fontsize=10, labelpad=10)
        ax.set_ylim(0, top)
        ax.set_xlim(-0.55, len(scenarios) - 0.45)
        ax.yaxis.set_major_formatter(
            FuncFormatter(lambda value, _: self._number(value))
        )
        if chart.percent:
            ax.set_yticks(range(0, 101, 25))
        else:
            ax.yaxis.set_major_locator(MaxNLocator(nbins=6, integer=True))

        width = min(0.20, 0.78 / len(protocols))
        scale = 100 if chart.percent else 1
        missing = partial = False
        for protocol_index, protocol in enumerate(protocols):
            offset = (protocol_index - (len(protocols) - 1) / 2) * width
            for index, scenario in enumerate(scenarios):
                x = index + offset
                row = data.get((int(scenario["scenario_id"]), protocol, metric))
                color = self._color(protocol)
                if not self._has_value(row):
                    missing = True
                    cap_marker = chart.filename == "lifetime_by_scenario"
                    y = self.config.max_rounds if cap_marker else top * 0.036
                    if cap_marker:
                        ax.plot(
                            x,
                            y,
                            marker="^",
                            markersize=5,
                            markerfacecolor="white",
                            markeredgecolor=color,
                            zorder=4,
                        )
                    ax.annotate(
                        "NR",
                        (x, y),
                        xytext=(0, 5 if cap_marker else 0),
                        textcoords="offset points",
                        ha="center",
                        va="bottom",
                        fontsize=8,
                        color=color,
                    )
                    continue
                mean = float(row["mean"]) * scale
                sd = float(row["sample_sd"]) * scale
                count = int(row["runs_with_value"])
                label = self._number(mean, decimals=1 if chart.percent else 0)
                if count < self.config.repetitions:
                    partial = True
                    label += f"\nn={count}"
                ax.bar(
                    x,
                    mean,
                    color=color,
                    width=width * 0.83,
                    yerr=((min(mean, sd),), (sd,)) if sd else None,
                    capsize=2.6,
                    error_kw={"linewidth": 0.9, "ecolor": self.INK},
                )
                if mean == 0:
                    ax.plot(x, 0, marker="_", markersize=9, color=color, clip_on=False)
                if (
                    chart.filename != "pdr_by_scenario"
                    or count < self.config.repetitions
                ):
                    ax.annotate(
                        label,
                        (x, mean + sd),
                        xytext=(0, 4),
                        textcoords="offset points",
                        ha="center",
                        va="bottom",
                        fontsize=8,
                    )
        return missing, partial

    @staticmethod
    def _has_value(row: dict[str, Any] | None) -> bool:
        return bool(
            row
            and int(row["runs_with_value"]) > 0
            and math.isfinite(float(row["mean"]))
            and math.isfinite(float(row["sample_sd"]))
        )

    def _color(self, protocol: str) -> str:
        return self.COLORS.get(protocol, "#65788F")

    @classmethod
    def _scenario_label(cls, scenario: dict[str, Any]) -> str:
        energy = (
            str(float(scenario["initial_energy_j"]))
            .removesuffix(".0")
            .replace(".", ",")
        )
        return (
            f"S{scenario['scenario_id']}\n"
            f"E₀ {energy} J · BS ({float(scenario['base_station_x_m']):g}, "
            f"{float(scenario['base_station_y_m']):g})"
        )

    @staticmethod
    def _number(value: float, decimals: int = 0) -> str:
        return f"{value:,.{decimals}f}".translate(str.maketrans(",.", ".,"))
