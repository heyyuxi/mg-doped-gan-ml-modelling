"""Render local showcase artifacts from accepted tables, without recalculating energies."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import math
from collections import Counter
from pathlib import Path

from research_cohort_labels import COHORT_LABELS


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/research_results/source_k4_cohort_sensitivity.csv"
OUTPUT = ROOT / "examples/interactive"
COLORS = {"July1": "#0072B2", "July2": "#D55E00", "July3": "#009E73", "pooled": "#333333"}
TEMPERATURES = (1.0, 100.0, 298.15, 500.0, 1000.0)
BALANCED = "delta_balanced_Fnorm_VN_minus_Mgi_eV"
HOVER_COLUMNS = (
    "delta_raw_Fnorm_VN_minus_Mgi_eV",
    "GaN_exchange_added_to_raw_gap_eV",
    "delta_balanced_Fnorm_eV_per_Mg",
)
TITLE = "Balanced mechanism gap at k = 4"
GAP_LABEL = "F<sub>norm</sub>(V<sub>N</sub>) − F<sub>norm</sub>(Mg<sub>i</sub>) [eV/cell]"
GAP_MATHTEXT = r"$F_{\mathrm{norm}}(\mathrm{V}_{\mathrm{N}}) - F_{\mathrm{norm}}(\mathrm{Mg}_{\mathrm{i}})$"
TEMPERATURE_LABEL = "Analysis temperature [K]"
SIGN = "Positive favors Mg<sub>i</sub>. Negative favors V<sub>N</sub> in the sampled comparison."
SIGN_MATHTEXT = r"Positive favors $\mathrm{Mg}_{\mathrm{i}}$. Negative favors $\mathrm{V}_{\mathrm{N}}$ in the sampled comparison."
LIMITS = (
    "Finite-sample summaries after GaN reservoir correction. The Pooled trace does not establish "
    "a robust mechanism preference. These data do not establish equilibrium, convergence, "
    "physical entropy, or charged-defect thermodynamics."
)
ENERGY_ROLES = {
    "July1": "archived_relaxed_energy",
    "July2": "single_point_energy",
    "July3": "single_point_energy",
}
GEOMETRY_COUNTS = {("July1", "included"): 9002, ("July1", "missing"): 2998,
                   ("July2", "included"): 12000, ("July3", "included"): 12000}


def plotly_notice():
    vendor = ROOT / "research/vendor"
    license_text = (vendor / "Plotly-LICENSE.txt").read_bytes().decode("utf-8")
    third_party = (vendor / "Plotly-THIRD-PARTY-NOTICES.txt").read_text(encoding="utf-8")
    notice = license_text + "\n" + third_party
    if "</script" in notice.lower():
        raise ValueError("Plotly notices must be safe to embed in HTML")
    return '<script type="text/plain" id="plotly-notices">\n' + notice + '</script>\n'


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def read_gaps(path):
    rows = read_rows(path)
    points = {}
    for row in rows:
        key = (row["ensemble"], float(row["T_K"]))
        values = tuple(float(row[name]) for name in (BALANCED, *HOVER_COLUMNS))
        if row["k"] != "4" or key in points or not all(map(math.isfinite, values)):
            raise ValueError(f"Invalid or duplicate k=4 point: {key}")
        points[key] = values
    if points.keys() != {(cohort, t) for cohort in COLORS for t in TEMPERATURES}:
        raise ValueError("Expected each of the five accepted temperatures in all four cohorts")
    return {cohort: [points[cohort, t] for t in TEMPERATURES] for cohort in COLORS}


def write_plotly(points, path):
    import plotly.graph_objects as go

    fig = go.Figure()
    for cohort, values in points.items():
        fig.add_scatter(
            x=list(TEMPERATURES), y=[value[0] for value in values],
            customdata=[value[1:] for value in values], name=COHORT_LABELS[cohort], legendgroup=cohort,
            mode="lines+markers",
            line=dict(color=COLORS[cohort], dash="dash" if cohort == "pooled" else "solid"),
            hovertemplate=(
                "<b>%{fullData.name}</b><br>Analysis temperature: %{x:.2f} K"
                "<br>Balanced gap: %{y:.6f} eV/cell"
                "<br>Raw gap: %{customdata[0]:.6f} eV/cell"
                "<br>GaN correction: %{customdata[1]:.6f} eV/cell"
                "<br>Balanced gap per Mg: %{customdata[2]:.6f} eV/Mg<extra></extra>"
            ),
        )
    fig.update_layout(
        template="plotly_white", height=475, margin=dict(l=75, r=20, t=65, b=65),
        hovermode="closest", xaxis_title=TEMPERATURE_LABEL, yaxis_title=GAP_LABEL,
        legend=dict(orientation="h", y=1.02, yanchor="bottom"),
    )
    fig.update_xaxes(tickvals=TEMPERATURES, ticktext=[f"{t:g}" for t in TEMPERATURES], tickangle=-30)
    fig.update_yaxes(zeroline=True, zerolinewidth=1.3, zerolinecolor="#687783")
    plot = fig.to_html(
        full_html=False, include_plotlyjs=True, div_id="k4-cohort-gap",
        config=dict(responsive=True, displaylogo=False),
    )
    path.write_text(
        '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'{plotly_notice()}'
        f'<title>{TITLE}</title></head><body style="font-family:system-ui,sans-serif;color:#18323f">\n'
        '<main style="max-width:76rem;margin:auto;padding:0 0.75rem">\n'
        f'<h1>{TITLE}</h1>\n'
        '<p>Click a cohort in the legend to toggle it. Hover over a marker to inspect the source values.</p>\n'
        f'{plot}\n<p>{SIGN}</p>\n<p>{LIMITS}</p>\n'
        f'<p>Source table <code>{SOURCE.name}</code>. Lines connect the five analysis temperatures.</p>\n'
        '</main></body></html>\n',
        encoding="utf-8", newline="\n",
    )


def write_preview(points, path):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    fig, ax = plt.subplots(figsize=(8.5, 4.8), facecolor="white")
    fig.subplots_adjust(left=0.13, right=0.97, bottom=0.27, top=0.76)
    fig.suptitle(TITLE, y=0.97, fontsize=17, fontweight="bold", color="#18323f")
    for cohort, values in points.items():
        ax.plot(
            TEMPERATURES, [value[0] for value in values], label=COHORT_LABELS[cohort], color=COLORS[cohort],
            linestyle="--" if cohort == "pooled" else "-", marker="o", linewidth=1.8,
        )
    ax.set(xlabel=TEMPERATURE_LABEL, ylabel=f"{GAP_MATHTEXT} [eV/cell]")
    ax.set_xticks(TEMPERATURES, [f"{t:g}" for t in TEMPERATURES])
    ax.tick_params(axis="x", labelrotation=30)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    ax.axhline(0, color="#687783", linewidth=0.9, zorder=1)
    ax.grid(axis="y", color="#d9e0e5", linewidth=0.7)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.02), frameon=False, ncol=4)
    fig.text(0.13, 0.095, SIGN_MATHTEXT, fontsize=9, color="#35434d")
    fig.text(0.13, 0.05, "Finite-sample summaries after GaN reservoir correction.",
             fontsize=9, color="#35434d")
    fig.savefig(path, dpi=180, facecolor="white")
    plt.close(fig)


def select_relaxed_rows(dataset):
    def key(row):
        return row["cohort"], row["structure_id"]

    raw_rows = read_rows(dataset / "raw_energies.csv")
    raw_by_id = {key(row): row for row in raw_rows}
    if len(raw_by_id) != len(raw_rows):
        raise ValueError("Duplicate structure IDs within an energy cohort")

    counts = Counter()
    candidates = {}
    for row in read_rows(dataset / "dataset_manifest.csv"):
        cohort, structure_id = key(row)
        raw = raw_by_id.pop(key(row), None)
        if raw is None or any(row.get(field) != value for field, value in raw.items()):
            raise ValueError(f"Manifest and raw energy differ for {cohort} {structure_id}")
        if row["energy_role"] != ENERGY_ROLES[cohort] or row["eligibility"] != "sampled_replay_accepted":
            raise ValueError(f"Unexpected energy lineage for {cohort} {structure_id}")

        status = row["relaxed_status"]
        counts[cohort, status] += 1
        if status == "missing":
            if any(row[field] for field in ("cif_sha256", "relaxed_archive_sha256", "relaxed_dataset_path")):
                raise ValueError(f"Unexpected relaxed metadata for missing CIF: {structure_id}")
            continue

        digest = row["cif_sha256"]
        if (status != "included" or not row["relaxed_dataset_path"] or not digest
                or digest != row["relaxed_archive_sha256"]):
            raise ValueError(f"Unexpected relaxed manifest hash for {cohort} {structure_id}")
        if row["k_nominal"] == "4":
            group = cohort, row["mechanism"]
            sample_order = int(row["sample"]), structure_id
            if group not in candidates or sample_order < candidates[group][0]:
                candidates[group] = sample_order, row

    groups = [(cohort, mechanism) for cohort in ENERGY_ROLES for mechanism in ("vn", "mgi")]
    if raw_by_id or counts != GEOMETRY_COUNTS or candidates.keys() != set(groups):
        raise ValueError("Expected 33,002 relaxed matches, 2,998 missing July1 CIFs, and six k=4 groups")
    return [candidates[group][1] for group in groups]


def write_chemiscope(dataset, path):
    import chemiscope
    from ase.io import read

    rows = select_relaxed_rows(dataset)
    structures = []
    relaxed_root = (dataset / "structures/relaxed").resolve()
    for row in rows:
        cif = (dataset / row["relaxed_dataset_path"]).resolve()
        if not cif.is_relative_to(relaxed_root):
            raise ValueError(f"Expected a CIF below structures/relaxed: {row['structure_id']}")
        content = cif.read_bytes()
        if hashlib.sha256(content).hexdigest() != row["cif_sha256"]:
            raise ValueError(f"Relaxed CIF does not match energy ledger: {row['structure_id']}")
        atoms = read(io.BytesIO(content), format="cif")
        expected = {element: int(row[f"{element}_atoms"]) for element in ("Ga", "Mg", "N")}
        if Counter(atoms.get_chemical_symbols()) != expected or not atoms.pbc.all():
            raise ValueError(f"Unexpected composition or periodicity: {row['structure_id']}")
        structures.append(atoms)

    properties = {
        label: {"target": "structure", "values": [row[field] for row in rows]}
        for label, field in {
            "Cohort": "cohort", "Energy role": "energy_role",
            "Structure ID": "structure_id", "Relaxed CIF SHA-256": "cif_sha256",
        }.items()
    }
    properties["Mechanism"] = {
        "target": "structure", "values": [{"vn": "VN", "mgi": "Mgi"}[row["mechanism"]] for row in rows],
    }
    energies = [float(row["total_energy_eV_cell"]) for row in rows]
    if not all(map(math.isfinite, energies)):
        raise ValueError("Expected finite total cell energies for the six selected relaxed structures")
    properties["Total energy"] = {
        "target": "structure", "values": energies, "units": "eV/cell",
        "description": "Ledger total energy for this relaxed geometry. Cell compositions and energy roles differ.",
    }
    data = chemiscope.create_input(
        structures=structures, properties=properties,
        metadata={
            "name": "Relaxed GaN at k = 4",
            "description": (
                "Lowest available sample index per cohort and mechanism, independent of energy. "
                "July1 roles are historical archived energies with unknown convergence and checkpoint lineage. "
                "July2 and July3 roles are MACE-MPA-0 medium single points on archived relaxed geometries. "
                "Missing July1 relaxed structures were excluded. Total energies describe individual cells; "
                "the six examples do not support a mechanism ranking or population inference."
            ),
        },
        settings={
            "map": {
                "x": {"property": "Cohort"}, "y": {"property": "Mechanism"},
                "color": {"property": ""}, "symbol": "Mechanism",
            },
            "structure": [{"unitCell": True}],
        },
    )
    with path.open("wb") as stream, gzip.GzipFile(fileobj=stream, mode="wb", mtime=0, filename="") as zipped:
        zipped.write(json.dumps(data, separators=(",", ":"), allow_nan=False).encode("utf-8"))
    print(f"{path.name}: {len(rows)} hash-verified CIFs from 33,002 matched relaxed records")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE, help="accepted k=4 source CSV")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT)
    parser.add_argument("--dataset-dir", type=Path, help="opt in to Chemiscope using the local accepted dataset")
    args = parser.parse_args()
    points = read_gaps(args.source)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_plotly(points, args.output_dir / "k4_cohort_gap.html")
    write_preview(points, args.output_dir / "k4_cohort_gap.png")
    if args.dataset_dir is not None:
        write_chemiscope(args.dataset_dir, args.output_dir / "k4_relaxed_structures.chemiscope.json.gz")


if __name__ == "__main__":
    main()
