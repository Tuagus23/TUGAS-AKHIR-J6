"""Compare simulated lifetime milestones with Mote and Jagtap (2023)."""

from pathlib import Path
from typing import Any

from wsn_sim.reporting import write_csv


# Tabel 3 has transposed entries. Use the labeled bars in Figures 8 and 10.
PAPER_RESULTS = (
    (1, "Tabel 2 / Gambar 3", {
        "LEACH": (525, 700, 1181),
        "PEGASIS": (321, 1600, 1866),
        "ATREEN": (584, 867, 4000),
    }),
    (2, "Tabel 2 / Gambar 4", {
        "LEACH": (713, 1200, 1761),
        "PEGASIS": (883, 2450, 2798),
        "ATREEN": (772, 1400, 4200),
    }),
    (3, "Tabel 2 / Gambar 5 dan 6", {
        "LEACH": (1046, 1600, 2200),
        "PEGASIS": (684, 3482, 3817),
        "ATREEN": (1255, 1729, 5000),
    }),
    (4, "Gambar 8", {
        "LEACH": (1279, 1600, 2893),
        "PEGASIS": (406, 2000, 4400),
        "ATREEN": (1376, 2114, 5001),
    }),
    (5, "Gambar 10", {
        "LEACH": (1612, 2667, 3213),
        "PEGASIS": (1036, 2100, 4400),
        "ATREEN": (1591, 2454, 5001),
    }),
    (3, "Tabel 4 / Gambar 13", {
        "LEACH": (713, 1200, 1761),
        "PEGASIS": (883, 2450, 2798),
        "DEEC": (611, 1800, 4707),
        "ATREEN": (772, 1400, 4950),
    }),
)


def save_paper_comparison(output_dir: Path, summaries: list[dict[str, Any]]) -> Path:
    by_metric = {
        (row["scenario_id"], row["protocol"], row["metric"]): row
        for row in summaries
    }
    rows = []
    for scenario_id, reference, protocols in PAPER_RESULTS:
        for protocol, rounds in protocols.items():
            for metric, paper_value in zip(("FND_round", "HND_round", "LND_round"), rounds):
                simulation = by_metric[scenario_id, protocol, metric]
                mean = simulation["mean"]
                rows.append({
                    "scenario_id": scenario_id,
                    "paper_reference": reference,
                    "protocol": protocol,
                    "metric": metric,
                    "paper_rounds": paper_value,
                    "simulation_mean_rounds": mean,
                    "simulation_sample_sd": simulation["sample_sd"],
                    "runs_with_value": simulation["runs_with_value"],
                    "simulation_minus_paper_rounds": mean - paper_value if mean != "" else "",
                })
    path = output_dir / "paper_comparison.csv"
    write_csv(path, list(rows[0]), rows)
    save_atreen_chart(output_dir / "charts" / "atreen_vs_paper.svg", rows)
    return path


def save_atreen_chart(path: Path, rows: list[dict[str, Any]]) -> None:
    from matplotlib import rc_context
    from matplotlib.figure import Figure
    from matplotlib.ticker import FuncFormatter

    # Show each unique scenario once. Case 3 has its own rows in the CSV.
    primary = [
        row for row in rows
        if row["protocol"] == "ATREEN" and row["paper_reference"] != "Tabel 4 / Gambar 13"
    ]
    figure = Figure(figsize=(11.8, 4.6), layout="constrained")
    figure.suptitle("Masa hidup ATREEN tanpa SAW", fontsize=17, fontweight="bold")
    axes = figure.subplots(1, 3, sharex=True, sharey=True)
    for axis, metric, title in zip(
        axes, ("FND_round", "HND_round", "LND_round"),
        ("FND · node pertama mati", "HND · separuh node mati", "LND · seluruh node mati"),
    ):
        values = [row for row in primary if row["metric"] == metric]
        positions = range(len(values))
        paper = [int(row["paper_rounds"]) for row in values]
        simulated = [float(row["simulation_mean_rounds"] or 0) for row in values]
        paper_bars = axis.barh(
            [i - .17 for i in positions], paper, height=.30, color="#2C658D", label="Paper"
        )
        sim_bars = axis.barh(
            [i + .17 for i in positions], simulated, height=.30, color="#B45E31", label="Simulasi · rata-rata per skenario"
        )
        axis.bar_label(paper_bars, labels=[f"{v:,.0f}".replace(",", ".") for v in paper], padding=4, fontsize=8)
        axis.bar_label(
            sim_bars,
            labels=[
                f"{v:,.0f}".replace(",", ".") if row["simulation_mean_rounds"] != "" else "NR"
                for v, row in zip(simulated, values)
            ],
            padding=4, fontsize=8,
        )
        axis.set(yticks=list(positions), yticklabels=[f"S{v['scenario_id']}" for v in values],
                 xlim=(0, 6000), xticks=(0, 2000, 4000, 6000), xlabel="Ronde")
        axis.set_title(title, fontsize=11, loc="left", pad=9)
        axis.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.0f}".replace(",", ".")))
        axis.grid(axis="x", color="#E3E9EC", linewidth=.8)
        axis.set_axisbelow(True)
        axis.spines[["top", "right", "left"]].set_visible(False)
        axis.spines["bottom"].set_color("#AEBCC3")
        axis.tick_params(axis="both", length=0, labelsize=9, pad=6)
    axes[0].invert_yaxis()
    handles, labels = axes[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc="outside lower center", ncols=2, frameon=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    with rc_context({"svg.hashsalt": "atreen-paper-comparison"}):
        figure.savefig(path, metadata={"Date": None})
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf-8")
