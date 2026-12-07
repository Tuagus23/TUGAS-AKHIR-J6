"""Plot the generated SAW weight results with Matplotlib."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

from matplotlib import pyplot as plt
from matplotlib.ticker import FuncFormatter


class WeightSensitivityPlots:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        with (output_dir / "summary.csv").open(
            encoding="utf-8-sig", newline=""
        ) as file:
            self.summary = {
                (row["case"], row["metric"]): row for row in csv.DictReader(file)
            }
        metadata = json.loads((output_dir / "config.json").read_text(encoding="utf-8"))
        self.cases = [case["code"] for case in metadata["cases"]]
        self.cap = metadata["config"]["max_rounds"]
        self.repetitions = metadata["config"]["repetitions"]
        self.comparison_round = metadata["comparison_round"]

    def render(self) -> None:
        with plt.rc_context(
            {
                "axes.spines.top": False,
                "axes.spines.right": False,
                "axes.labelcolor": "#243246",
                "text.color": "#17283d",
                "axes.axisbelow": True,
                "grid.color": "#dce3eb",
                "font.size": 10,
            }
        ):
            self._lifetime()
            self._tradeoff()

    def _lifetime(self) -> None:
        fig, ax = plt.subplots(figsize=(10, 5.4), layout="constrained")
        ax.set_title("Masa hidup jaringan menurut bobot SAW", loc="left", weight="bold")
        ax.set_ylabel("Ronde")
        ax.grid(axis="y")
        ax.yaxis.set_major_formatter(
            FuncFormatter(lambda value, _: self._number(value))
        )
        width = 0.24
        has_censored_runs = False
        for index, (stage, color) in enumerate(
            (("FND", "#286096"), ("HND", "#0e776d"), ("LND", "#c26922"))
        ):
            rows = [self.summary[case, f"{stage}_capped_round"] for case in self.cases]
            values = [float(row["mean"]) for row in rows]
            sd = [float(row["sample_sd"]) for row in rows]
            bars = ax.bar(
                [i + (index - 1) * width for i in range(len(self.cases))],
                values,
                width=width,
                color=color,
                yerr=sd,
                capsize=3,
                error_kw={"elinewidth": 0.9, "ecolor": "#293749"},
                label=stage,
            )
            for case, bar, mean, spread in zip(self.cases, bars, values, sd):
                observed = int(self.summary[case, f"{stage}_round"]["runs_with_value"])
                marker = "*" if observed < self.repetitions else ""
                if marker:
                    has_censored_runs = True
                ax.annotate(
                    f"{self._number(mean)}{marker}",
                    (bar.get_x() + bar.get_width() / 2, mean + spread),
                    xytext=(0, 4),
                    textcoords="offset points",
                    ha="center",
                    fontsize=8,
                )
        ax.set_xticks(
            range(len(self.cases)),
            [
                f"{case}\n{self.summary[case, 'HND_round']['label']}"
                for case in self.cases
            ],
        )
        ax.margins(y=0.15)
        ax.set_ylim(bottom=0)
        ax.legend(frameon=False, ncols=3, loc="upper left")
        note = f"Rata-rata ± 1 simpangan baku dari {self.repetitions} seed."
        if has_censored_runs:
            note += f" * Tahap belum tercapai pada sebagian seed hingga ronde {self._number(self.cap)}."
        fig.supxlabel(note, fontsize=9)
        self._save(fig, "lifetime")

    def _tradeoff(self) -> None:
        fig, ax = plt.subplots(figsize=(8.5, 5.6), layout="constrained")
        ax.set_title("Hubungan transmisi dan HND", loc="left", weight="bold")
        ax.set_xlabel(
            f"Rata-rata transmisi hingga ronde {self._number(self.comparison_round)} (paket)"
        )
        has_censored_hnd = any(
            int(self.summary[case, "HND_round"]["runs_with_value"]) < self.repetitions
            for case in self.cases
        )
        hnd_label = (
            "Rata-rata HND hingga batas simulasi (ronde)"
            if has_censored_hnd
            else "Rata-rata HND (ronde)"
        )
        ax.set_ylabel(hnd_label)
        ax.xaxis.set_major_formatter(
            FuncFormatter(lambda value, _: self._number(value))
        )
        ax.yaxis.set_major_formatter(
            FuncFormatter(lambda value, _: self._number(value))
        )
        ax.grid()
        offsets = {
            "B1": (7, -12),
            "B2": (7, 9),
            "B3": (-7, 9),
            "B4": (-7, 9),
            "B5": (7, 9),
        }
        for case in self.cases:
            tx = float(self.summary[case, "transmissions_at_comparison_round"]["mean"])
            hnd = float(self.summary[case, "HND_capped_round"]["mean"])
            ax.scatter(
                tx,
                hnd,
                marker="s" if case == "B4" else "o",
                color="#c26922" if case == "B4" else "#286096",
                s=52,
                zorder=3,
            )
            offset = offsets[case]
            ax.annotate(
                case,
                (tx, hnd),
                xytext=offset,
                textcoords="offset points",
                ha="left" if offset[0] > 0 else "right",
                weight="bold",
            )
        ax.margins(x=0.13, y=0.15)
        fig.supxlabel(
            "Lebih ke kiri = transmisi lebih sedikit. Lebih ke atas = separuh node bertahan lebih lama. "
            "Kotak = baseline.",
            fontsize=9,
        )
        self._save(fig, "lifetime_vs_transmissions")

    def _save(self, fig: plt.Figure, name: str) -> None:
        fig.savefig(self.output_dir / f"{name}.png", dpi=220)
        plt.close(fig)

    @staticmethod
    def _number(value: float) -> str:
        return f"{value:,.0f}".replace(",", ".")


if __name__ == "__main__":
    WeightSensitivityPlots(Path(__file__).parent / "results" / "saw_weights").render()
