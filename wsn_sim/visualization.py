"""Create separate metric charts and reproducible network topology images."""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any, ClassVar
from xml.sax.saxutils import escape

from wsn_sim.config import SimulationConfig


class ComparisonDashboard:
    """Render separate metric charts, grouping FND/HND/LND in one lifetime chart."""

    COLORS: ClassVar[dict[str, str]] = {
        "LEACH": "#245A9B",
        "ATREEN+Usulan": "#D96B19",
    }

    def __init__(self, config: SimulationConfig) -> None:
        self.config = config

    def render(
        self, output_dir: Path, aggregate_rows: list[dict[str, Any]]
    ) -> list[Path]:
        output_dir.mkdir(parents=True, exist_ok=True)
        values = {
            (str(row["protocol"]), str(row["metric"])): (
                float(row["mean"]),
                float(row["sample_sd"]),
            )
            for row in aggregate_rows
            if row.get("mean") not in (None, "")
            and row.get("sample_sd") not in (None, "")
        }
        protocols = [
            protocol
            for protocol in ("LEACH", "ATREEN+Usulan")
            if any(key[0] == protocol for key in values)
        ]
        specs = [
            {
                "filename": "comparison_lifetime.svg",
                "title": "Masa hidup jaringan",
                "categories": [
                    ("FND", "FND_round"),
                    ("HND", "HND_round"),
                    ("LND", "LND_round"),
                ],
                "unit": "Ronde",
                "maximum": 5000,
                "ticks": [0, 1000, 2000, 3000, 4000, 5000],
                "scale": 1,
                "format": "integer",
                "note": "FND: energi node pertama ≤0  ·  HND: 50/100 mati  ·  LND: 100/100 mati.",
            },
            self._single_metric(
                "Total transmisi",
                "total_transmissions",
                "Paket",
                120000,
                [0, 30000, 60000, 90000, 120000],
                "Transmisi anggota→CH ditambah transmisi CH→BS.",
                filename="comparison_total_transmisi.svg",
            ),
            self._single_metric(
                "Konsumsi energi total",
                "network_energy_consumed_j",
                "Energi (J)",
                220,
                [0, 50, 100, 150, 200],
                "Total konsumsi seluruh node; 200 J saat semua baterai habis.",
                value_format="joule",
                filename="comparison_konsumsi_energi_total.svg",
            ),
            self._single_metric(
                "Packet Delivery Ratio (PDR)",
                "PDR",
                "Persen",
                110,
                [0, 25, 50, 75, 100],
                "Paket diterima ÷ paket dikirim; kanal simulasi dianggap ideal.",
                scale=100,
                value_format="percent",
                filename="comparison_PDR.svg",
            ),
            {
                "filename": "comparison_coverage.svg",
                "title": "Coverage",
                "categories": [
                    ("FND", "coverage_at_FND"),
                    ("HND", "coverage_at_HND"),
                    ("LND", "coverage_at_LND"),
                ],
                "unit": "Persen area",
                "maximum": 110,
                "ticks": [0, 25, 50, 75, 100],
                "scale": 100,
                "format": "percent",
                "note": (
                    f"Area tercakup node hidup; Rs={self.config.sensing_radius_m:g} m; "
                    f"grid={self.config.coverage_grid_step_m:g} m. Coverage LND=0% saat semua node mati."
                ),
            },
            self._single_metric(
                "Transmission Sending Ratio (TSR)",
                "TSR",
                "Persen data",
                110,
                [0, 25, 50, 75, 100],
                "Data/paket yang dipilih untuk dikirim ÷ seluruh data tersedia.",
                scale=100,
                value_format="percent",
                filename="comparison_TSR.svg",
            ),
        ]

        paths = []
        for spec in specs:
            output_path = output_dir / spec["filename"]
            self._render_chart(output_path, spec, protocols, values)
            paths.append(output_path)
        for old_name in (
            "comparison_FND.svg",
            "comparison_HND.svg",
            "comparison_LND.svg",
        ):
            old_chart = output_dir / old_name
            if old_chart.exists():
                old_chart.unlink()
        return paths

    @staticmethod
    def _single_metric(
        title: str,
        metric: str,
        unit: str,
        maximum: float,
        ticks: list[float],
        note: str,
        scale: float = 1.0,
        value_format: str = "integer",
        filename: str | None = None,
    ) -> dict[str, Any]:
        return {
            "filename": filename or f"comparison_{title.lower().replace(' ', '_')}.svg",
            "title": title,
            "categories": [("Rata-rata simulasi", metric)],
            "unit": unit,
            "maximum": maximum,
            "ticks": ticks,
            "scale": scale,
            "format": value_format,
            "note": note,
        }

    def _render_chart(
        self,
        output_path: Path,
        spec: dict[str, Any],
        protocols: list[str],
        values: dict[tuple[str, str], tuple[float, float]],
    ) -> None:
        width, height = 1020, 640
        plot_left, plot_right = 125, 975
        plot_top, plot_bottom = 160, 490
        plot_height = plot_bottom - plot_top
        plot_width = plot_right - plot_left
        maximum = spec["maximum"]
        ticks = spec["ticks"]
        highest_value = max(
            (
                (values[(protocol, metric)][0] + values[(protocol, metric)][1])
                * spec["scale"]
                for _, metric in spec["categories"]
                for protocol in protocols
                if (protocol, metric) in values
            ),
            default=0.0,
        )
        if highest_value > maximum:
            tick_step = ticks[1] - ticks[0] if len(ticks) > 1 else maximum / 5
            maximum = math.ceil(highest_value * 1.08 / tick_step) * tick_step
            ticks = list(range(0, int(maximum) + 1, int(tick_step)))
        style = (
            "<style>.metric-chart text{font-family:Arial,sans-serif;fill:#16263B}"
            ".metric-chart .title{font-size:30px;font-weight:700}"
            ".metric-chart .subtitle{font-size:16px;fill:#51657D}"
            ".metric-chart .tick{font-size:13px;fill:#596D83}"
            ".metric-chart .category{font-size:14px;font-weight:600}"
            ".metric-chart .value{font-size:14px;font-weight:700}"
            ".metric-chart .note{font-size:13px;fill:#41566F}"
            ".metric-chart .grid{stroke:#E3E9F1;stroke-width:1}</style>"
        )
        svg = [
            f'<svg class="metric-chart" xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="chart-title chart-desc">',
            f'<title id="chart-title">{escape(spec["title"])}</title>',
            f'<desc id="chart-desc">Grafik batang perbandingan LEACH dan ATREEN+Usulan, rata-rata dari {self.config.repetitions} seed. Garis galat menunjukkan satu simpangan baku sampel.</desc>',
            '<rect width="100%" height="100%" fill="#FFFFFF"/>',
            style,
            '<text x="56" y="52" class="title">' + escape(spec["title"]) + "</text>",
            f'<text x="56" y="82" class="subtitle">Rata-rata ± simpangan baku · {self.config.repetitions} seed berpasangan</text>',
        ]
        self._draw_legend(svg, protocols)

        for tick in ticks:
            tick_y = plot_bottom - tick / maximum * plot_height
            svg.append(
                f'<line x1="{plot_left}" y1="{tick_y:.1f}" x2="{plot_right}" y2="{tick_y:.1f}" class="grid"/>'
            )
            tick_format = "integer" if spec["format"] == "joule" else spec["format"]
            label = self._format_value(tick, tick_format)
            svg.append(
                f'<text x="{plot_left - 12}" y="{tick_y + 4:.1f}" text-anchor="end" class="tick">{label}</text>'
            )
        svg.append(
            f'<line x1="{plot_left}" y1="{plot_top}" x2="{plot_left}" y2="{plot_bottom}" stroke="#718399" stroke-width="1.2"/>'
        )
        svg.append(
            f'<line x1="{plot_left}" y1="{plot_bottom}" x2="{plot_right}" y2="{plot_bottom}" stroke="#718399" stroke-width="1.2"/>'
        )
        svg.append(
            f'<text x="36" y="{(plot_top + plot_bottom) / 2:.1f}" transform="rotate(-90 36 {(plot_top + plot_bottom) / 2:.1f})" text-anchor="middle" class="tick">{escape(spec["unit"])}</text>'
        )

        categories = spec["categories"]
        group_width = plot_width / len(categories)
        bar_width = min(88.0, group_width / max(2.45, len(protocols) * 1.55))
        separation = bar_width * 1.32
        for category_index, (category, metric) in enumerate(categories):
            center = plot_left + (category_index + 0.5) * group_width
            for protocol_index, protocol in enumerate(protocols):
                result = values.get((protocol, metric))
                if result is None:
                    continue
                mean, sd = result
                mean *= spec["scale"]
                sd *= spec["scale"]
                offset = (protocol_index - (len(protocols) - 1) / 2) * separation
                bar_x = center + offset - bar_width / 2
                bar_height = max(0.0, mean / maximum * plot_height)
                bar_y = plot_bottom - bar_height
                color = self.COLORS.get(protocol, "#68788A")
                svg.append(
                    f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_width:.1f}" height="{bar_height:.1f}" rx="3" fill="{color}"/>'
                )

                error_x = center + offset
                error_top = (
                    plot_bottom - min(maximum, mean + sd) / maximum * plot_height
                )
                error_bottom = plot_bottom - max(0.0, mean - sd) / maximum * plot_height
                svg.append(
                    f'<line x1="{error_x:.1f}" y1="{error_top:.1f}" x2="{error_x:.1f}" y2="{error_bottom:.1f}" stroke="#1D2D40" stroke-width="1.7"/>'
                )
                for y in (error_top, error_bottom):
                    svg.append(
                        f'<line x1="{error_x - 7:.1f}" y1="{y:.1f}" x2="{error_x + 7:.1f}" y2="{y:.1f}" stroke="#1D2D40" stroke-width="1.7"/>'
                    )
                label_decimals = 1 if spec["format"] == "percent" else 0
                label = self._format_value(mean, spec["format"], label_decimals)
                label_y = max(plot_top + 16, error_top - 9)
                svg.append(
                    f'<text x="{error_x:.1f}" y="{label_y:.1f}" text-anchor="middle" class="value">{label}</text>'
                )
            svg.append(
                f'<text x="{center:.1f}" y="{plot_bottom + 29}" text-anchor="middle" class="category">{escape(category)}</text>'
            )

        svg.append(f'<text x="56" y="565" class="note">{escape(spec["note"])}</text>')
        svg.append(
            '<text x="56" y="595" class="note">Batang = rata-rata · garis galat = ±1 SD · sumbu dimulai dari nol.</text>'
        )
        svg.append(
            f'<text x="{plot_right}" y="595" text-anchor="end" class="note">Jumlah run: {self.config.repetitions}</text>'
        )
        svg.append("</svg>")
        output_path.write_text("\n".join(svg), encoding="utf-8")

    def _draw_legend(self, svg: list[str], protocols: list[str]) -> None:
        x = 690
        for protocol in protocols:
            color = self.COLORS.get(protocol, "#62748E")
            svg.append(
                f'<rect x="{x}" y="105" width="17" height="17" rx="3" fill="{color}"/>'
            )
            svg.append(
                f'<text x="{x + 25}" y="119" class="subtitle">{escape(protocol)}</text>'
            )
            x += 190

    @staticmethod
    def _format_value(value: float, format_type: str, decimals: int = 0) -> str:
        if format_type == "percent":
            return f"{value:.{decimals}f}".replace(".", ",") + "%"
        if format_type == "joule":
            return f"{value:.0f} J"
        return f"{value:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")


class TopologyVisualizer:
    """Draw the initial sensor placement for each paired Monte Carlo seed."""

    def __init__(self, config: SimulationConfig) -> None:
        self.config = config

    def render_all(self, output_dir: Path, seeds: list[int]) -> list[Path]:
        output_dir.mkdir(parents=True, exist_ok=True)
        paths = []
        for seed in sorted(set(seeds)):
            path = output_dir / f"topology_seed_{seed}.svg"
            self._render_one(path, seed)
            paths.append(path)
        return paths

    def _render_one(self, output_path: Path, seed: int) -> None:
        scale = min(
            5.0,
            560 / self.config.area_width_m,
            1050 / max(self.config.area_height_m, self.config.base_station_y_m + 10),
        )
        x_max = max(self.config.area_width_m, self.config.base_station_x_m + 35)
        y_max = max(self.config.area_height_m, self.config.base_station_y_m) + 10
        left, top = 145, 150
        plot_width, plot_height = x_max * scale, y_max * scale
        right, bottom = left + plot_width, top + plot_height
        width, height = int(right + 140), int(bottom + 110)
        rng = random.Random(seed)
        positions = [
            (
                rng.random() * self.config.area_width_m,
                rng.random() * self.config.area_height_m,
            )
            for _ in range(self.config.node_count)
        ]
        style = (
            ".topology text{font-family:Arial,sans-serif;fill:#16263B}"
            ".topology .title{font-size:28px;font-weight:700}"
            ".topology .sub{font-size:15px;fill:#51657D}"
            ".topology .tick{font-size:13px;fill:#596D83}"
            ".topology .legend{font-size:14px;font-weight:600}"
            ".topology .grid{stroke:#E5EBF2;stroke-width:1}"
            ".topology .outer{stroke:#C8D2DE;stroke-width:1;fill:none}"
            ".topology .field{fill:#F3F7FC;stroke:#6F8195;stroke-width:1.6}"
        )
        svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="topology-title topology-desc">',
            f'<title id="topology-title">Topologi jaringan, seed {seed}</title>',
            f'<desc id="topology-desc">Sebaran awal {self.config.node_count} node sensor pada area {self.config.area_width_m:g} kali {self.config.area_height_m:g} meter. Base station berada di koordinat ({self.config.base_station_x_m:g}, {self.config.base_station_y_m:g}) meter.</desc>',
            '<rect width="100%" height="100%" fill="#FFFFFF"/>',
            f"<style>{style}</style>",
            '<g class="topology">',
            f'<text x="55" y="48" class="title">Topologi jaringan · seed {seed}</text>',
            f'<text x="55" y="78" class="sub">{self.config.node_count} sensor · area {self.config.area_width_m:g} × {self.config.area_height_m:g} m · BS ({self.config.base_station_x_m:g}, {self.config.base_station_y_m:g}) m</text>',
            '<circle cx="63" cy="116" r="5" fill="#245A9B"/><text x="77" y="121" class="legend">Node sensor</text>',
            '<path d="M 225 107 L 234 116 L 225 125 L 216 116 Z" fill="#B93C43"/><text x="244" y="121" class="legend">Base station</text>',
            f'<rect x="{left}" y="{top}" width="{plot_width:.1f}" height="{plot_height:.1f}" fill="#FFFFFF"/>',
        ]
        for tick in range(0, int(x_max) + 1, 20):
            x = left + tick * scale
            svg.append(
                f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{bottom}" class="grid"/>'
            )
            if tick <= self.config.area_width_m:
                svg.append(
                    f'<text x="{x:.1f}" y="{bottom + 23}" text-anchor="middle" class="tick">{tick}</text>'
                )
        for tick in range(0, int(y_max) + 1, 50):
            y = top + (y_max - tick) * scale
            svg.append(
                f'<line x1="{left}" y1="{y:.1f}" x2="{right:.1f}" y2="{y:.1f}" class="grid"/>'
            )
            svg.append(
                f'<text x="{left - 14}" y="{y + 4:.1f}" text-anchor="end" class="tick">{tick}</text>'
            )

        field_top = top + (y_max - self.config.area_height_m) * scale
        field_bottom = top + y_max * scale
        field_width = self.config.area_width_m * scale
        svg.append(
            f'<rect x="{left}" y="{field_top:.1f}" width="{field_width:.1f}" height="{self.config.area_height_m * scale:.1f}" class="field"/>'
        )
        for tick in range(0, int(self.config.area_width_m) + 1, 20):
            x = left + tick * scale
            svg.append(
                f'<line x1="{x:.1f}" y1="{field_top:.1f}" x2="{x:.1f}" y2="{field_bottom:.1f}" class="grid"/>'
            )
        for tick in range(0, int(self.config.area_height_m) + 1, 20):
            y = field_bottom - tick * scale
            svg.append(
                f'<line x1="{left}" y1="{y:.1f}" x2="{left + field_width:.1f}" y2="{y:.1f}" class="grid"/>'
            )

        for node_x, node_y in positions:
            x = left + node_x * scale
            y = top + (y_max - node_y) * scale
            svg.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4.2" fill="#245A9B" fill-opacity="0.78" stroke="#FFFFFF" stroke-width="0.7"/>'
            )

        bs_x = left + self.config.base_station_x_m * scale
        bs_y = top + (y_max - self.config.base_station_y_m) * scale
        svg.append(
            f'<path d="M {bs_x:.1f} {bs_y - 9:.1f} L {bs_x + 9:.1f} {bs_y:.1f} L {bs_x:.1f} {bs_y + 9:.1f} L {bs_x - 9:.1f} {bs_y:.1f} Z" fill="#B93C43" stroke="#FFFFFF" stroke-width="1"/>'
        )
        svg.append(
            f'<text x="{bs_x + 17:.1f}" y="{bs_y + 5:.1f}" class="legend">BS ({self.config.base_station_x_m:g}, {self.config.base_station_y_m:g}) m</text>'
        )
        svg.append(
            f'<rect x="{left}" y="{top}" width="{plot_width:.1f}" height="{plot_height:.1f}" class="outer"/>'
        )
        svg.append(
            f'<text x="{left + field_width / 2:.1f}" y="{bottom + 51}" text-anchor="middle" class="tick">x (m)</text>'
        )
        svg.append(
            f'<text x="42" y="{top + plot_height / 2:.1f}" transform="rotate(-90 42 {top + plot_height / 2:.1f})" text-anchor="middle" class="tick">y (m)</text>'
        )
        svg.append(
            f'<text x="55" y="{height - 23}" class="sub">'
            "Posisi awal ini dipakai bersama oleh protokol yang dibandingkan.</text>"
        )
        svg.append("</g>")
        svg.append("</svg>")
        output_path.write_text("\n".join(svg), encoding="utf-8")


class ScenarioComparisonVisualizer:
    """Render metric charts comparing protocol results across scenarios."""

    COLORS: ClassVar[dict[str, str]] = {
        "LEACH": ComparisonDashboard.COLORS["LEACH"],
        "DEEC": "#0E776D",
        "PEGASIS": "#75539A",
        "ATREEN+Usulan": ComparisonDashboard.COLORS["ATREEN+Usulan"],
    }

    def __init__(self, config: SimulationConfig) -> None:
        self.config = config

    def render(
        self,
        output_dir: Path,
        aggregate_rows: list[dict[str, Any]],
        scenarios: list[dict[str, Any]],
    ) -> list[Path]:
        output_dir.mkdir(parents=True, exist_ok=True)
        values = {
            (int(row["scenario_id"]), str(row["protocol"]), str(row["metric"])): (
                float(row["mean"]),
                float(row["sample_sd"]),
            )
            for row in aggregate_rows
            if row.get("mean") not in (None, "")
            and row.get("sample_sd") not in (None, "")
        }
        present = {str(row["protocol"]) for row in aggregate_rows}
        protocol_names = [name for name in self.COLORS if name in present]
        protocol_names.extend(sorted(present - self.COLORS.keys()))
        specs = [
            {
                "filename": "lifetime_by_scenario.svg",
                "title": "Masa hidup jaringan per skenario",
                "panels": [
                    self._panel("FND", "FND_round", "Ronde", 2000, 500),
                    self._panel("HND", "HND_round", "Ronde", 4000, 1000),
                    self._panel("LND", "LND_round", "Ronde", 5000, 1000),
                ],
                "note": "Sumbu tiap tahap dimulai dari nol; bandingkan protokol pada skenario yang sama.",
            },
            {
                "filename": "transmissions_by_scenario.svg",
                "title": "Total transmisi per skenario",
                "panels": [
                    self._panel(
                        "Total transmisi", "total_transmissions", "Paket", 120000, 30000
                    )
                ],
                "note": "Jumlah pengiriman data antarnode ditambah pengiriman ke BS.",
            },
            {
                "filename": "energy_by_scenario.svg",
                "title": "Konsumsi energi total per skenario",
                "panels": [
                    self._panel(
                        "Energi total",
                        "network_energy_consumed_j",
                        "Energi (J)",
                        220,
                        50,
                    )
                ],
                "note": "Jumlah energi yang terkonsumsi seluruh node sampai simulasi berakhir.",
            },
            {
                "filename": "pdr_by_scenario.svg",
                "title": "PDR per skenario",
                "panels": [
                    self._panel(
                        "Packet Delivery Ratio",
                        "PDR",
                        "Persen",
                        110,
                        25,
                        "percent",
                        100,
                    )
                ],
                "note": "Paket diterima ÷ paket dikirim. Kanal simulasi dianggap ideal.",
            },
            {
                "filename": "coverage_by_scenario.svg",
                "title": "Coverage per skenario",
                "panels": [
                    self._panel(
                        "Coverage saat FND",
                        "coverage_at_FND",
                        "Persen area",
                        110,
                        25,
                        "percent",
                        100,
                    ),
                    self._panel(
                        "Coverage saat HND",
                        "coverage_at_HND",
                        "Persen area",
                        110,
                        25,
                        "percent",
                        100,
                    ),
                    self._panel(
                        "Coverage saat LND",
                        "coverage_at_LND",
                        "Persen area",
                        110,
                        25,
                        "percent",
                        100,
                    ),
                ],
                "note": f"Minimal satu node hidup dalam radius {self.config.sensing_radius_m:g} m; grid {self.config.coverage_grid_step_m:g} m.",
            },
            {
                "filename": "tsr_by_scenario.svg",
                "title": "TSR per skenario",
                "panels": [
                    self._panel(
                        "Transmission Sending Ratio",
                        "TSR",
                        "Persen data",
                        110,
                        25,
                        "percent",
                        100,
                    )
                ],
                "note": "Data/paket yang dipilih untuk dikirim ÷ seluruh data/paket tersedia.",
            },
        ]

        paths = []
        for spec in specs:
            path = output_dir / spec["filename"]
            self._render_one(path, spec, scenarios, protocol_names, values)
            paths.append(path)
        return paths

    @staticmethod
    def _panel(
        title: str,
        metric: str,
        unit: str,
        maximum: float,
        step: float,
        value_format: str = "integer",
        scale: float = 1.0,
    ) -> dict[str, Any]:
        return {
            "title": title,
            "metric": metric,
            "unit": unit,
            "maximum": maximum,
            "step": step,
            "format": value_format,
            "scale": scale,
        }

    def _render_one(
        self,
        path: Path,
        spec: dict[str, Any],
        scenarios: list[dict[str, Any]],
        protocols: list[str],
        values: dict[tuple[int, str, str], tuple[float, float]],
    ) -> None:
        width = 1550
        header_height = 145
        panel_stride = 230
        height = header_height + len(spec["panels"]) * panel_stride + 110
        plot_left, plot_right = 112, 1490
        plot_width = plot_right - plot_left
        style = (
            ".scenario-chart text{font-family:Arial,sans-serif;fill:#16263B}"
            ".scenario-chart .title{font-size:29px;font-weight:700}"
            ".scenario-chart .subtitle{font-size:15px;fill:#51657D}"
            ".scenario-chart .panel-title{font-size:16px;font-weight:700}"
            ".scenario-chart .tick{font-size:12px;fill:#596D83}"
            ".scenario-chart .category{font-size:12px;font-weight:600}"
            ".scenario-chart .value{font-size:12px;font-weight:700}"
            ".scenario-chart .note{font-size:13px;fill:#41566F}"
            ".scenario-chart .grid{stroke:#E3E9F1;stroke-width:1}"
        )
        svg = [
            f'<svg class="scenario-chart" xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="scenario-title scenario-desc">',
            f'<title id="scenario-title">{escape(spec["title"])}</title>',
            (
                f'<desc id="scenario-desc">Grafik batang untuk {escape(", ".join(protocols))} '
                f"dengan {self.config.repetitions} seed berpasangan.</desc>"
            ),
            '<rect width="100%" height="100%" fill="#FFFFFF"/>',
            f"<style>{style}</style>",
            f'<text x="56" y="48" class="title">{escape(spec["title"])}</text>',
            f'<text x="56" y="78" class="subtitle">Rata-rata ± simpangan baku · {self.config.repetitions} seed berpasangan · S6 identik dengan S3</text>',
        ]
        self._draw_legend(svg, protocols)
        group_width = plot_width / max(1, len(scenarios))
        bar_width = min(48.0, group_width / max(4.5, len(protocols) * 1.38))
        separation = bar_width * 1.3

        for panel_index, panel in enumerate(spec["panels"]):
            panel_y = header_height + panel_index * panel_stride
            plot_top, plot_bottom = panel_y + 33, panel_y + 171
            plot_height = plot_bottom - plot_top
            maximum = panel["maximum"]
            highest = max(
                (
                    (
                        values[(int(s["scenario_id"]), protocol, panel["metric"])][0]
                        + values[(int(s["scenario_id"]), protocol, panel["metric"])][1]
                    )
                    * panel["scale"]
                    for s in scenarios
                    for protocol in protocols
                    if (int(s["scenario_id"]), protocol, panel["metric"]) in values
                    and all(
                        math.isfinite(v)
                        for v in values[
                            (int(s["scenario_id"]), protocol, panel["metric"])
                        ]
                    )
                ),
                default=0.0,
            )
            step = panel["step"]
            if highest > maximum:
                maximum = math.ceil(highest * 1.08 / step) * step
            ticks = list(range(0, int(maximum) + 1, int(step)))
            svg.append(
                f'<text x="{plot_left}" y="{panel_y + 18}" class="panel-title">{escape(panel["title"])}</text>'
            )

            for tick in ticks:
                y = plot_bottom - tick / maximum * plot_height
                svg.append(
                    f'<line x1="{plot_left}" y1="{y:.1f}" x2="{plot_right}" y2="{y:.1f}" class="grid"/>'
                )
                tick_format = (
                    "integer" if panel["format"] == "joule" else panel["format"]
                )
                label = ComparisonDashboard._format_value(tick, tick_format)
                svg.append(
                    f'<text x="{plot_left - 10}" y="{y + 4:.1f}" text-anchor="end" class="tick">{label}</text>'
                )
            svg.append(
                f'<line x1="{plot_left}" y1="{plot_top}" x2="{plot_left}" y2="{plot_bottom}" stroke="#718399" stroke-width="1.2"/>'
            )
            svg.append(
                f'<line x1="{plot_left}" y1="{plot_bottom}" x2="{plot_right}" y2="{plot_bottom}" stroke="#718399" stroke-width="1.2"/>'
            )
            axis_y = (plot_top + plot_bottom) / 2
            svg.append(
                f'<text x="33" y="{axis_y:.1f}" transform="rotate(-90 33 {axis_y:.1f})" text-anchor="middle" class="tick">{escape(panel["unit"])}</text>'
            )

            for scenario_index, scenario in enumerate(scenarios):
                scenario_id = int(scenario["scenario_id"])
                center = plot_left + (scenario_index + 0.5) * group_width
                for protocol_index, protocol in enumerate(protocols):
                    offset = (protocol_index - (len(protocols) - 1) / 2) * separation
                    x = center + offset
                    result = values.get((scenario_id, protocol, panel["metric"]))
                    if result is None or not all(math.isfinite(v) for v in result):
                        svg.append(
                            f'<text x="{x:.1f}" y="{plot_bottom - 5}" text-anchor="middle" class="value">NR</text>'
                        )
                        continue
                    mean, sd = result
                    mean *= panel["scale"]
                    sd *= panel["scale"]
                    bar_height = max(0.0, mean / maximum * plot_height)
                    bar_y = plot_bottom - bar_height
                    color = self.COLORS.get(protocol, "#68788A")
                    svg.append(
                        f'<rect x="{x - bar_width / 2:.1f}" y="{bar_y:.1f}" width="{bar_width:.1f}" height="{bar_height:.1f}" rx="3" fill="{color}"/>'
                    )
                    error_top = (
                        plot_bottom - min(maximum, mean + sd) / maximum * plot_height
                    )
                    error_bottom = (
                        plot_bottom - max(0.0, mean - sd) / maximum * plot_height
                    )
                    svg.append(
                        f'<line x1="{x:.1f}" y1="{error_top:.1f}" x2="{x:.1f}" y2="{error_bottom:.1f}" stroke="#1D2D40" stroke-width="1.5"/>'
                    )
                    for error_y in (error_top, error_bottom):
                        svg.append(
                            f'<line x1="{x - 5:.1f}" y1="{error_y:.1f}" x2="{x + 5:.1f}" y2="{error_y:.1f}" stroke="#1D2D40" stroke-width="1.5"/>'
                        )
                    decimals = 1 if panel["format"] == "percent" else 0
                    value_label = ComparisonDashboard._format_value(
                        mean, panel["format"], decimals
                    )
                    label_y = max(plot_top + 13, error_top - 6)
                    svg.append(
                        f'<text x="{x:.1f}" y="{label_y:.1f}" text-anchor="middle" class="value">{value_label}</text>'
                    )

                if panel_index == len(spec["panels"]) - 1:
                    energy = self._format_energy(float(scenario["initial_energy_j"]))
                    bs_x = float(scenario["base_station_x_m"])
                    bs_y = float(scenario["base_station_y_m"])
                    svg.append(
                        f'<text x="{center:.1f}" y="{plot_bottom + 20}" text-anchor="middle" class="category">'
                        f'<tspan x="{center:.1f}">S{scenario_id} · E₀={energy} J</tspan>'
                        f'<tspan x="{center:.1f}" dy="15">BS=({bs_x:g},{bs_y:g}) m</tspan></text>'
                    )

        footer_y = height - 78
        svg.append(
            f'<text x="56" y="{footer_y}" class="note">{escape(spec["note"])}</text>'
        )
        max_rounds = f"{self.config.max_rounds:,}".replace(",", ".")
        svg.append(
            f'<text x="56" y="{height - 50}" class="note">NR = milestone belum tercapai dalam {max_rounds} ronde.</text>'
        )
        svg.append(
            f'<text x="56" y="{height - 22}" class="note">Batang = rata-rata · garis galat = ±1 SD · S6 mengulang parameter S3.</text>'
        )
        svg.append("</svg>")
        path.write_text("\n".join(svg), encoding="utf-8")

    def _draw_legend(self, svg: list[str], protocols: list[str]) -> None:
        x = 1490 - 190 * len(protocols)
        for protocol in protocols:
            color = self.COLORS.get(protocol, "#68788A")
            svg.append(
                f'<rect x="{x}" y="103" width="16" height="16" rx="3" fill="{color}"/>'
            )
            svg.append(
                f'<text x="{x + 23}" y="116" class="subtitle">{escape(protocol)}</text>'
            )
            x += 190

    @staticmethod
    def _format_energy(value: float) -> str:
        return f"{value:g}".replace(".", ",")
