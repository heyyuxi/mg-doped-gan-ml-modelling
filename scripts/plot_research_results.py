"""Regenerate research figures and source tables from supplied analysis inputs.

Pass paths to --dataset-dir, --source-dir, and --output-dir. The source path is required.
No energy calculation or model inference is performed.
"""

import argparse
import csv
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.layout_engine import ConstrainedLayoutEngine
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

from research_cohort_labels import COHORT_LABELS


class CorrectionPanelLayout(ConstrainedLayoutEngine):
    """Keep Figure 1's published layout when the correction labels get wider."""

    def __init__(self, cohorts):
        super().__init__()
        self.cohorts = cohorts

    def execute(self, figure):
        axes = figure.axes[1]
        positions = range(len(self.cohorts))
        axes.set_yticks(positions, self.cohorts)
        try:
            return super().execute(figure)
        finally:
            axes.set_yticks(positions, [COHORT_LABELS[cohort] for cohort in self.cohorts])


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, default=Path("dataset"),
                        help="dataset manifest directory (default: ./dataset)")
    parser.add_argument("--source-dir", type=Path, required=True,
                        help="aggregate replay directory (required)")
    parser.add_argument("--output-dir", type=Path, default=Path("research-figures"),
                        help="figure output directory (default: ./research-figures)")
    return parser.parse_args()


def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def close(value, expected):
    return math.isclose(float(value), expected, rel_tol=0, abs_tol=1e-8)


def build_composition(manifest):
    grouped = {}
    for row in manifest:
        key = (row["cohort"], row["mechanism"], int(row["k_nominal"]))
        values = {name: int(row[name]) for name in ("Mg_atoms", "Ga_atoms", "N_atoms")}
        if key in grouped and grouped[key] != values:
            raise ValueError(f"inconsistent composition for {key}")
        grouped[key] = values

    rows = []
    for (cohort, mechanism, k), composition in sorted(
        grouped.items(), key=lambda item: (("July1", "July2", "July3").index(item[0][0]), item[0][1], item[0][2])
    ):
        mg = composition["Mg_atoms"]
        ga = composition["Ga_atoms"]
        n = composition["N_atoms"]
        cations = ga + mg
        if cations <= 0:
            raise ValueError(f"nonpositive Ga+Mg count for {(cohort, mechanism, k)}")
        rows.append({
            "cohort": cohort,
            "mechanism": mechanism,
            "k_nominal": str(k),
            "Mg_atoms": str(mg),
            "Ga_atoms": str(ga),
            "N_atoms": str(n),
            "nominal_Mg_per_180_parent_cation_sites_pct": f"{100 * mg / 180:.6f}",
            "actual_Mg_per_Ga_plus_Mg_pct": f"{100 * mg / cations:.6f}",
            "Mg_substitutional": str(2 * k if mechanism == "mgi" else 3 * k),
            "Mg_interstitial": str(k if mechanism == "mgi" else 0),
            "N_vacancies_from_180": str(k if mechanism == "vn" else 0),
        })
    return rows


def main():
    args = arguments()
    dataset_dir = args.dataset_dir.resolve()
    source_dir = args.source_dir.resolve()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    gaps = read_csv(source_dir / "mechanism_gaps.csv")
    ensemble = read_csv(source_dir / "ensemble_metrics.csv")
    manifest = read_csv(dataset_dir / "dataset_manifest.csv")
    cohorts = ("July1", "July2", "July3", "pooled")

    # Source table A: pooled and cohort balanced gaps by k at 298.15 K.
    subset = [r for r in gaps if close(r["T_K"], 298.15) and r["ensemble"] in cohorts]
    subset.sort(key=lambda r: (cohorts.index(r["ensemble"]), int(r["k"])))
    fields = ["ensemble", "k", "T_K", "delta_raw_Fnorm_VN_minus_Mgi_eV",
              "GaN_exchange_added_to_raw_gap_eV", "delta_balanced_Fnorm_VN_minus_Mgi_eV",
              "delta_balanced_Fnorm_eV_per_Mg"]
    write_csv(output_dir / "source_balanced_gap_298K.csv", fields,
              [{key: row[key] for key in fields} for row in subset])

    # Source table B: k=4 raw and balanced cohort gaps at all temperatures.
    k_sensitivity = [r for r in gaps if int(r["k"]) == 4 and r["ensemble"] in cohorts]
    k_sensitivity.sort(key=lambda r: (float(r["T_K"]), cohorts.index(r["ensemble"])))
    write_csv(output_dir / "source_k4_cohort_sensitivity.csv", fields,
              [{key: row[key] for key in fields} for row in k_sensitivity])

    # Source table C: k=4 ESS at 298.15 K, all cohorts and both mechanisms.
    ess = [r for r in ensemble if int(r["k"]) == 4 and close(r["T_K"], 298.15) and r["ensemble"] in cohorts]
    ess.sort(key=lambda r: (cohorts.index(r["ensemble"]), r["mechanism"]))
    ess_fields = ["ensemble", "mechanism", "k", "T_K", "S", "ESS", "top1_weight", "Fnorm_eV"]
    write_csv(output_dir / "source_k4_ESS_298K.csv", ess_fields,
              [{key: row[key] for key in ess_fields} for row in ess])

    # Source table D: stoichiometry plus two explicitly defined Mg fractions.
    composition = build_composition(manifest)
    composition_fields = list(composition[0])
    write_csv(output_dir / "source_composition_by_k.csv", composition_fields, composition)

    plot_figures(subset, k_sensitivity, ess, composition, output_dir)
    print(f"figures_written=3 source_tables_written=4 manifest_rows={len(manifest)} "
          f"composition_rows={len(composition)} k4_298K_ess_rows={len(ess)}")


def plot_figures(subset, k_sensitivity, ess, composition, output_dir):
    colors = {"July1": "#0072B2", "July2": "#D55E00", "July3": "#009E73", "pooled": "#333333"}
    cohorts = tuple(colors)
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10,
        "axes.labelsize": 9, "legend.fontsize": 8, "figure.dpi": 130,
        "savefig.dpi": 300, "axes.spines.top": False, "axes.spines.right": False,
    })

    # Figure 1: reservoir balancing, energetic gap, and both Mg denominators.
    fig, axs = plt.subplots(1, 3, figsize=(11.6, 4.15), layout="constrained")
    gap_label = r"$\Delta F_{\mathrm{norm}}\;(V_{\mathrm{N}} - \mathrm{Mg}_{\mathrm{i}})$"
    ax = axs[0]
    for cohort in cohorts:
        rows = [r for r in subset if r["ensemble"] == cohort]
        ax.plot([int(r["k"]) for r in rows], [float(r["delta_balanced_Fnorm_eV_per_Mg"]) for r in rows],
                marker="o", ms=4, lw=1.6, label=COHORT_LABELS[cohort], color=colors[cohort],
                ls="--" if cohort == "pooled" else "-")
    ax.axhline(0, color="0.45", lw=0.8)
    ax.set_title("A  Balanced gap", loc="left", fontsize=12, fontweight="bold")
    ax.set(xlabel="Nominal loading, k", ylabel=f"{gap_label} [eV/Mg]")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.35), ncol=2)

    ax = axs[1]
    rows = [r for r in subset if int(r["k"]) == 4]
    rows.sort(key=lambda r: cohorts.index(r["ensemble"]))
    for i, row in enumerate(rows):
        raw = float(row["delta_raw_Fnorm_VN_minus_Mgi_eV"])
        balanced = float(row["delta_balanced_Fnorm_VN_minus_Mgi_eV"])
        color = colors[row["ensemble"]]
        ax.plot([balanced, raw], [i, i], color=color, lw=1.5, alpha=0.85)
        ax.scatter(raw, i, color=color, marker="o", s=35, zorder=3)
        ax.scatter(balanced, i, color=color, marker="D", s=28, zorder=3)
        ax.text(balanced + 1.2, i + 0.13, f"{balanced:.2f}", color=color,
                ha="left", va="bottom", fontsize=8)
    ax.axvline(0, color="0.45", lw=0.8)
    correction_cohorts = [r["ensemble"] for r in rows]
    ax.set_yticks(range(len(rows)), [COHORT_LABELS[cohort] for cohort in correction_cohorts])
    ax.set_xlim(-2, 55)
    ax.set_title("B  Correction at k = 4", loc="left", fontsize=12, fontweight="bold")
    ax.set(xlabel=f"{gap_label} [eV/cell]", ylim=(-0.40, len(rows) - 0.55))
    correction_markers = [Line2D([], [], color="#555555", ls="", marker=marker, label=label)
                          for marker, label in (("o", "Raw"), ("D", "GaN-balanced"))]
    ax.legend(handles=correction_markers, frameon=False, loc="lower center",
              bbox_to_anchor=(0.5, -0.35), ncol=2)

    ax = axs[2]
    mechanism_styles = {"mgi": ("#0072B2", "o"), "vn": ("#D55E00", "^")}
    mechanism_labels = {"mgi": r"$\mathrm{Mg}_{\mathrm{i}}$", "vn": r"$V_{\mathrm{N}}$"}
    for mechanism in ("mgi", "vn"):
        color, marker = mechanism_styles[mechanism]
        rows = [r for r in composition if r["mechanism"] == mechanism and r["cohort"] == "July1"]
        for field, label, linestyle in (
            ("nominal_Mg_per_180_parent_cation_sites_pct", "nominal", "-"),
            ("actual_Mg_per_Ga_plus_Mg_pct", "actual", "--"),
        ):
            ax.plot([int(r["k_nominal"]) for r in rows], [float(r[field]) for r in rows],
                    color=color, marker=marker, ms=4, lw=1.5, ls=linestyle,
                    markerfacecolor="white" if linestyle == "--" else color,
                    markeredgecolor=color,
                    label=f"{mechanism_labels[mechanism]} {label}")
    ax.set_title("C  Mg fractions", loc="left", fontsize=12, fontweight="bold")
    ax.set(xlabel="Nominal loading, k", ylabel="Mg / cation sites [%]")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.35), ncol=2)

    fig.suptitle("Mechanism comparison at 298.15 K and Mg composition",
                 fontsize=15, fontweight="bold")
    fig.set_layout_engine(CorrectionPanelLayout(correction_cohorts))
    fig.savefig(output_dir / "figure1_balancing_composition.png", bbox_inches="tight")
    fig.savefig(output_dir / "figure1_balancing_composition.pdf", bbox_inches="tight")
    plt.close(fig)

    # Figure 2: cohort-to-cohort gap and effective sample size at k=4, 298 K.
    fig, axs = plt.subplots(1, 2, figsize=(10.8, 4.4), constrained_layout=True)
    ax = axs[0]
    selected_gaps = [r for r in subset if int(r["k"]) == 4]
    selected_gaps.sort(key=lambda r: cohorts.index(r["ensemble"]))
    gap_colors = [colors[r["ensemble"]] for r in selected_gaps]
    gap_values = [float(r["delta_balanced_Fnorm_VN_minus_Mgi_eV"]) for r in selected_gaps]
    ax.bar(range(len(selected_gaps)), gap_values, color=gap_colors, width=0.68)
    ax.axhline(0, color="0.45", lw=0.8)
    ax.set_xticks(range(len(selected_gaps)), [COHORT_LABELS[r["ensemble"]] for r in selected_gaps])
    ax.set(title="A  Signed gap at k = 4, 298.15 K", xlabel="Energy cohort",
           ylabel=r"$F_{\mathrm{norm}}(\mathrm{V}_{\mathrm{N}}) - F_{\mathrm{norm}}(\mathrm{Mg}_{\mathrm{i}})$  [eV/cell]")
    ax.grid(axis="y", color="#d9e0e5", linewidth=0.7)

    ax = axs[1]
    cohort_positions = {cohort: i for i, cohort in enumerate(cohorts)}
    offsets = {"mgi": -0.12, "vn": 0.12}
    markers = {"mgi": "o", "vn": "^"}
    mechanism_colors = {"mgi": "#0072B2", "vn": "#D55E00"}
    for mechanism in ("mgi", "vn"):
        selected = [r for r in ess if r["mechanism"] == mechanism]
        for row in selected:
            x = cohort_positions[row["ensemble"]] + offsets[mechanism]
            value = float(row["ESS"])
            ax.scatter(x, value, marker=markers[mechanism], s=46,
                       color=mechanism_colors[mechanism], zorder=3,
                       label=f"{mechanism_labels[mechanism]} ESS" if row["ensemble"] == "July1" else None)
            ax.text(x, value * 1.08, f"{value:.2f}", ha="center", va="bottom",
                    fontsize=7, color=mechanism_colors[mechanism])
    ax.set_yscale("log")
    ax.set_xticks(range(4), [COHORT_LABELS[cohort] for cohort in cohorts])
    ax.set_ylim(0.8, 4)
    ax.set(title="B  Effective sample size at 298 K",
           ylabel="ESS  [effective states; log scale]", xlabel="Energy cohort")
    ax.legend(frameon=False, loc="upper left")
    fig.suptitle("Cohort sign change and concentrated statistical weights",
                 fontsize=13, fontweight="bold")
    fig.savefig(output_dir / "figure2_k4_sensitivity_ESS.png", bbox_inches="tight")
    fig.savefig(output_dir / "figure2_k4_sensitivity_ESS.pdf", bbox_inches="tight")
    plt.close(fig)

    # Figure 3: temperature dependence from the accepted k=4 source table.
    # This is a direct visualization of frozen output, not a new calculation.
    fig, ax = plt.subplots(figsize=(7.2, 4.3), constrained_layout=True)
    for cohort in cohorts:
        rows = [r for r in k_sensitivity if r["ensemble"] == cohort]
        rows.sort(key=lambda r: float(r["T_K"]))
        ax.plot([float(r["T_K"]) for r in rows],
                [float(r["delta_balanced_Fnorm_VN_minus_Mgi_eV"]) for r in rows],
                marker="o", ms=3.5, lw=1.7, label=COHORT_LABELS[cohort], color=colors[cohort],
                ls="--" if cohort == "pooled" else "-")
    ax.axhline(0, color="0.45", lw=0.8)
    ax.set(title="k = 4: balanced gap across analysis temperatures",
           xlabel="Analysis temperature, T  [K]",
           ylabel=r"$F_{\mathrm{norm}}(\mathrm{V}_{\mathrm{N}}) - F_{\mathrm{norm}}(\mathrm{Mg}_{\mathrm{i}})$  [eV/cell]")
    ax.legend(frameon=False, ncol=2)
    ax.grid(axis="y", color="#d9e0e5", linewidth=0.7)
    fig.savefig(output_dir / "figure3_k4_temperature_gap.png", bbox_inches="tight")
    fig.savefig(output_dir / "figure3_k4_temperature_gap.pdf", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
