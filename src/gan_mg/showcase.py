"""Analysis-only Showcase v1 helpers.

The synthetic path exercises the strict ingest/derive/mix engine. The
aggregate plotting path only visualizes previously computed CSV outputs and
does not derive scientific values from raw private rows.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import shutil
from pathlib import Path
from typing import Any

from gan_mg._mpl import BALANCED_GAP, F_NORM, MGI_LABEL, VN_LABEL, ensure_agg, mechanism_label
from gan_mg.run_engine import derive_run, ingest_bundle, mix_run


SYNTHETIC_TEMPERATURES_K = (100.0, 300.0, 500.0, 800.0, 1200.0)
SYNTHETIC_GROUPS = ("synthetic_cohort_A", "synthetic_cohort_B", "synthetic_cohort_C")
SYNTHETIC_K = 1
REFERENCE_ENERGIES = {"GaN": -10.0, "Mg3N2": -18.0}
_AGGREGATE_COLUMNS = {
    "ensemble_metrics.csv": ("ensemble", "mechanism", "k", "T_K", "S", "ESS", "top1_weight"),
    "mechanism_gaps.csv": (
        "ensemble", "k", "T_K", "delta_balanced_Fnorm_VN_minus_Mgi_eV",
        "lower_Fnorm_mechanism", "GaN_exchange_FU_to_reservoir",
    ),
    "group_sensitivity.csv": (
        "comparison", "from_ensemble", "to_ensemble", "T_K", "mechanism", "k",
        "from_S", "to_S", "delta_Fnorm_eV", "delta_ESS",
    ),
    "gap_sensitivity.csv": (
        "comparison", "from_ensemble", "to_ensemble", "T_K", "k",
        "delta_Fnorm_gap_eV", "lower_Fnorm_from", "lower_Fnorm_to",
    ),
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _write_csv(path: Path, columns: tuple[str, ...], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(columns), extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _source_cif(counts: dict[str, int], label: str) -> str:
    atoms = [f"{symbol} {symbol}{index}" for symbol, count in counts.items() for index in range(count)]
    return "\n".join((
        f"data_{label}",
        "_audit_creation_method 'SYNTHETIC QUICKSTART ONLY; NOT A MATERIAL STRUCTURE'",
        "_symmetry_space_group_name_H-M 'P 1'",
        "loop_",
        "_atom_site_type_symbol",
        "_atom_site_label",
        *atoms,
        "",
    ))


def _synthetic_records(bundle: Path, seed: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, str]]:
    """Create small deterministic, explicitly synthetic strict-engine inputs."""
    bundle.mkdir(parents=True, exist_ok=True)
    checkpoint = bundle / "synthetic_checkpoint.bin"
    checkpoint.write_bytes(b"SYNTHETIC QUICKSTART CHECKPOINT; no model was loaded\n")
    reference_path = bundle / "synthetic_reference.json"
    reference_payload = {
        "schema_version": 1,
        "reference_id": "synthetic-reference-v1",
        "energy_unit": "eV/FU",
        "energies": REFERENCE_ENERGIES,
    }
    _write_json(reference_path, reference_payload)
    reference_digest = _sha256(reference_path)
    checkpoint_digest = _sha256(checkpoint)
    protocol_path = bundle / "synthetic_protocol.json"
    _write_json(protocol_path, {
        "schema_version": 1,
        "protocol_id": "synthetic-protocol-v1",
        "reference_id": "synthetic-reference-v1",
        "reference_sha256": reference_digest,
        "checkpoint_sha256": checkpoint_digest,
    })
    protocol_digest = _sha256(protocol_path)

    rng = random.Random(seed)
    records: list[dict[str, Any]] = []
    raw_rows: list[dict[str, Any]] = []
    record_group: dict[str, str] = {}
    sample_number = 0
    for group_index, group in enumerate(SYNTHETIC_GROUPS):
        for mechanism in ("mgi", "vn"):
            counts = (
                {"Ga": 178, "Mg": 3, "N": 180}
                if mechanism == "mgi"
                else {"Ga": 177, "Mg": 3, "N": 179}
            )
            reference_eV = counts["Ga"] * REFERENCE_ENERGIES["GaN"] + (counts["Mg"] / 3) * REFERENCE_ENERGIES["Mg3N2"]
            for local_sample in range(1, 7):
                sample_number += 1
                # These arbitrary values are synthetic teaching data, not calculated energies.
                center = (0.025 if mechanism == "mgi" else 0.033) + 0.0025 * group_index
                target_mixing_eV = center + 0.0007 * local_sample + rng.uniform(-0.0003, 0.0003)
                total_energy_eV = reference_eV + target_mixing_eV
                identity = f"synthetic_pool|{mechanism}|k1|sample{sample_number}"
                label = f"synthetic_{mechanism}_{sample_number:02d}"
                source = bundle / f"{label}.cif"
                source.write_text(_source_cif(counts, label), encoding="utf-8")
                source_digest = _sha256(source)
                record = {
                    "schema_version": 1,
                    "scoped_id": f"synthetic/{group}/{mechanism}-k1-s{local_sample}",
                    "cohort": "synthetic_pool",
                    "role": "archived_relaxed_geometry_single_point",
                    "mechanism": mechanism,
                    "k": SYNTHETIC_K,
                    "sample": sample_number,
                    "source_sha256": source_digest,
                    "source_path": source.name,
                    "energy": total_energy_eV,
                    "energy_unit": "eV/cell",
                    "counts": counts,
                    "nominal_mg_over_180": 3 / 180,
                    "actual_mg_over_cations": 3 / (counts["Ga"] + 3),
                    "reference_id": "synthetic-reference-v1",
                    "reference_sha256": reference_digest,
                    "reference_path": reference_path.name,
                    "reference_energy_unit": "eV/FU",
                    "reference_energies_eV_per_fu": REFERENCE_ENERGIES,
                    "checkpoint_sha256": checkpoint_digest,
                    "checkpoint_path": checkpoint.name,
                    "protocol_id": "synthetic-protocol-v1",
                    "x-protocol": {"path": protocol_path.name, "sha256": protocol_digest},
                    "execution_state": "committed",
                    "physical_convergence": "unknown",
                    "identity_policy": "cohort-mechanism-k-sample-v1",
                    "identity_key": identity,
                }
                records.append(record)
                record_group[identity] = group
                raw_rows.append({
                    "data_classification": "SYNTHETIC_ONLY",
                    "design_group": group,
                    "identity_key": identity,
                    "mechanism": mechanism,
                    "k_nominal": SYNTHETIC_K,
                    "sample": sample_number,
                    "Ga_atoms": counts["Ga"],
                    "Mg_atoms": counts["Mg"],
                    "N_atoms": counts["N"],
                    "total_energy_eV_cell": f"{total_energy_eV:.12f}",
                })
    return records, raw_rows, record_group


def _run_variant(root: Path, name: str, records: list[dict[str, Any]], temperatures: tuple[float, ...]) -> tuple[dict[tuple[str, int, float], dict[str, Any]], dict[float, dict[str, Any]]]:
    variant = root / name
    bundle = variant / "synthetic_bundle"
    bundle.mkdir(parents=True, exist_ok=True)
    for item in records:
        source = item["source_path"]
        # Artifacts have already been created in the shared synthetic root bundle.
        source_path = root / "synthetic_bundle" / source
        shutil.copyfile(source_path, bundle / source)
        for key in ("checkpoint_path", "reference_path"):
            artifact = item[key]
            if not (bundle / artifact).exists():
                shutil.copyfile(root / "synthetic_bundle" / artifact, bundle / artifact)
        protocol = item["x-protocol"]["path"]
        if not (bundle / protocol).exists():
            shutil.copyfile(root / "synthetic_bundle" / protocol, bundle / protocol)
    records_path = bundle / "records.jsonl"
    records_path.write_text("".join(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n" for row in records), encoding="utf-8")
    ledger = variant / "synthetic_trusted_ledger.json"
    _write_json(ledger, {"schema_version": 1, "records": records})
    run_dir = variant / "synthetic_run"
    ingest = ingest_bundle(bundle, run_dir, ledger)
    derived = derive_run(run_dir, ledger)
    _write_json(variant / "synthetic_derived_energies.json", {
        "data_classification": "SYNTHETIC_ONLY",
        "sample_measure": derived["sample_measure"],
        "input_manifest_sha256": derived["input_manifest_sha256"],
        "records": derived["records"],
    })
    summaries: dict[tuple[str, int, float], dict[str, Any]] = {}
    gaps: dict[float, dict[str, Any]] = {}
    for temperature in temperatures:
        payload = mix_run(run_dir, temperature, ledger)
        for summary in payload["summaries"]:
            summaries[(summary["mechanism"].lower(), int(summary["k"]), float(temperature))] = summary
        for gap in payload["matched_gaps"]:
            gaps[float(temperature)] = gap
    _write_json(variant / "synthetic_ingest_receipt.json", {
        "data_classification": "SYNTHETIC_ONLY",
        "eligible_count": ingest["eligible_count"],
        "manifest_sha256": ingest["manifest_sha256"],
        "sample_measure": "equal_weight_finite_sample",
        "physical_convergence": "unknown (synthetic teaching records)",
    })
    return summaries, gaps


def _plot_synthetic(output: Path, summaries: dict[tuple[str, int, float], dict[str, Any]],
                    sensitivity: list[dict[str, Any]]) -> None:
    ensure_agg()
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10})
    fig, ax = plt.subplots(figsize=(8.0, 5.0), constrained_layout=True)
    colors = {"mgi": "#1769aa", "vn": "#c44e52"}
    for mechanism in ("mgi", "vn"):
        points = sorted((t, row) for (m, k, t), row in summaries.items() if m == mechanism and k == 1)
        ax.plot([t for t, _ in points], [row["F_norm_eV"] for _, row in points], marker="o",
                linewidth=2.2, color=colors[mechanism], label=f"{mechanism_label(mechanism)} (n={points[0][1]['sample_count']})")
    ax.set_title("SYNTHETIC DATA ONLY - finite-sample normalized free energy")
    ax.set_xlabel("Temperature (K)")
    ax.set_ylabel(f"{F_NORM} (eV/cell)")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False)
    fig.savefig(output / "synthetic_temperature_curves.png", dpi=320, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), sharex=True, constrained_layout=True)
    group_colors = dict(zip(SYNTHETIC_GROUPS, ("#4c78a8", "#f58518", "#54a24b")))
    for ax, mechanism in zip(axes, ("mgi", "vn")):
        for group, color in group_colors.items():
            points = sorted((float(row["temperature_K"]), float(row["delta_F_norm_eV"]))
                            for row in sensitivity if row["mechanism"] == mechanism and row["omitted_group"] == group)
            ax.plot([x for x, _ in points], [y for _, y in points], marker="o", linewidth=1.8,
                    color=color, label=f"omit {group[-1]}")
        ax.axhline(0, color="#555555", linewidth=0.9)
        ax.set_title(mechanism_label(mechanism))
        ax.set_xlabel("Temperature (K)")
        ax.grid(True, alpha=0.25)
    axes[0].set_ylabel(f"{F_NORM}(leave-one-out) − {F_NORM}(full) (eV/cell)")
    axes[1].legend(frameon=False, title="synthetic group")
    fig.suptitle("SYNTHETIC DATA ONLY - cohort omission sensitivity")
    fig.savefig(output / "synthetic_cohort_sensitivity.png", dpi=320, bbox_inches="tight")
    plt.close(fig)


def run_synthetic(output: Path, seed: int = 2401) -> list[Path]:
    """Generate and process a wholly synthetic bundle through the strict engine."""
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    base_bundle = output / "synthetic_bundle"
    records, raw_rows, record_group = _synthetic_records(base_bundle, seed)
    _write_csv(output / "synthetic_raw_energies.csv", tuple(raw_rows[0]), raw_rows)

    full_summaries, full_gaps = _run_variant(output, "synthetic_full", records, SYNTHETIC_TEMPERATURES_K)
    derived_path = output / "synthetic_full" / "synthetic_derived_energies.json"
    derived_data = json.loads(derived_path.read_text(encoding="utf-8"))
    derived_rows = [{"data_classification": "SYNTHETIC_ONLY", **row} for row in derived_data["records"]]
    _write_csv(output / "synthetic_derived_energies.csv", tuple(derived_rows[0]), derived_rows)

    thermo_rows: list[dict[str, Any]] = []
    for (mechanism, k, temperature), row in sorted(full_summaries.items()):
        thermo_rows.append({"data_classification": "SYNTHETIC_ONLY", "variant": "synthetic_full",
                            "mechanism": mechanism, "k_nominal": k, "temperature_K": temperature,
                            "sample_count": row["sample_count"], "F_sum_eV": row["F_sum_eV"],
                            "F_norm_eV": row["F_norm_eV"], "ESS": row["effective_sample_size"],
                            "sample_measure": row["sample_measure"]})
    _write_csv(output / "synthetic_thermo.csv", tuple(thermo_rows[0]), thermo_rows)
    gap_rows = [{"data_classification": "SYNTHETIC_ONLY", "temperature_K": temperature,
                 "k_nominal": gap["k"], "gap_convention": "F_norm(VN) - F_norm(Mgi); negative favors VN",
                 "F_norm_VN_minus_Mgi_eV": -gap["F_norm_Mgi_minus_VN_eV"]}
                for temperature, gap in sorted(full_gaps.items())]
    _write_csv(output / "synthetic_balanced_gaps.csv", tuple(gap_rows[0]), gap_rows)

    sensitivity_rows: list[dict[str, Any]] = []
    for omitted in SYNTHETIC_GROUPS:
        subset = [record for record in records if record_group[record["identity_key"]] != omitted]
        summaries, _ = _run_variant(output, f"synthetic_without_{omitted[-1]}", subset, SYNTHETIC_TEMPERATURES_K)
        for (mechanism, k, temperature), row in summaries.items():
            full = full_summaries[(mechanism, k, temperature)]
            sensitivity_rows.append({
                "data_classification": "SYNTHETIC_ONLY",
                "omitted_group": omitted,
                "mechanism": mechanism,
                "k_nominal": k,
                "temperature_K": temperature,
                "sample_count": row["sample_count"],
                "ESS": row["effective_sample_size"],
                "delta_F_norm_eV": row["F_norm_eV"] - full["F_norm_eV"],
            })
    _write_csv(output / "synthetic_cohort_sensitivity.csv", tuple(sensitivity_rows[0]), sensitivity_rows)

    _plot_synthetic(output, full_summaries, sensitivity_rows)
    _write_json(output / "synthetic_showcase_manifest.json", {
        "data_classification": "SYNTHETIC_ONLY",
        "disclaimer": "All energies, records, references, derivations, and results in this directory are generated teaching data; none are observations or private research results.",
        "seed": seed,
        "synthetic_record_count": len(records),
        "temperatures_K": list(SYNTHETIC_TEMPERATURES_K),
        "k_nominal": SYNTHETIC_K,
        "actual_mg_over_cations": {"Mgi": 3 / 181, "VN": 3 / 180},
        "gap_convention": "F_norm(VN) - F_norm(Mgi); negative favors VN, positive favors Mgi",
        "sample_measure": "equal_weight_finite_sample",
        "outputs": sorted(path.name for path in output.glob("synthetic_*") if path.is_file()),
    })
    return sorted(path for path in output.glob("synthetic_*") if path.is_file())


def _read_rows(path: Path, required: tuple[str, ...]) -> list[dict[str, str]]:
    with Path(path).open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or any(column not in reader.fieldnames for column in required):
            missing = [column for column in required if reader.fieldnames is None or column not in reader.fieldnames]
            raise ValueError(f"{path.name} missing required aggregate column(s): {', '.join(missing)}")
        return list(reader)


def plot_precomputed_aggregates(ensemble_metrics: Path, mechanism_gaps: Path,
                               group_sensitivity: Path, gap_sensitivity: Path,
                               output: Path) -> list[Path]:
    """Plot only already-computed aggregates; do not accept the raw energy ledger."""
    inputs = {
        "ensemble_metrics.csv": Path(ensemble_metrics),
        "mechanism_gaps.csv": Path(mechanism_gaps),
        "group_sensitivity.csv": Path(group_sensitivity),
        "gap_sensitivity.csv": Path(gap_sensitivity),
    }
    input_parents = {path.resolve().parent for path in inputs.values()}
    if len(input_parents) != 1:
        raise ValueError("all aggregate CSVs must come from the same approved directory")
    approved_dir = next(iter(input_parents))
    output = Path(output).resolve()
    try:
        output.relative_to(approved_dir)
    except ValueError as exc:
        raise ValueError("private aggregate outputs must stay under the aggregate input directory") from exc
    tables = {name: _read_rows(path, _AGGREGATE_COLUMNS[name]) for name, path in inputs.items()}
    for name, path in inputs.items():
        if not tables[name]:
            raise ValueError(f"{path} contains no aggregate rows")
    output.mkdir(parents=True, exist_ok=True)
    ensure_agg()
    import matplotlib.pyplot as plt

    pooled_gaps = [row for row in tables["mechanism_gaps.csv"] if row["ensemble"] == "pooled"]
    if not pooled_gaps:
        raise ValueError("mechanism_gaps.csv contains no precomputed pooled rows")
    metrics = [row for row in tables["ensemble_metrics.csv"]
               if row["ensemble"] in {"July1", "July2", "July3", "pooled"}]
    exact_rows = [{"ensemble": row["ensemble"], "mechanism": row["mechanism"], "k_nominal": row["k"],
                   "temperature_K": row["T_K"], "sample_count_S": row["S"],
                   "effective_sample_size_ESS": row["ESS"], "top1_weight": row["top1_weight"]}
                  for row in metrics]
    if not exact_rows:
        raise ValueError("ensemble_metrics.csv contains no precomputed pooled rows")
    _write_csv(output / "private_cohort_pooled_counts_ess.csv", tuple(exact_rows[0]), exact_rows)

    signed_gap_rows = [{key: row[key] for key in (
        "ensemble", "k", "T_K", "delta_balanced_Fnorm_VN_minus_Mgi_eV",
        "lower_Fnorm_mechanism", "GaN_exchange_FU_to_reservoir",
    )} for row in tables["mechanism_gaps.csv"]]
    _write_csv(output / "private_signed_balanced_gaps.csv", tuple(signed_gap_rows[0]), signed_gap_rows)

    # The private plot uses only precomputed aggregate columns. It deliberately
    # does not read raw energy inputs or any raw ledger.
    plt.rcParams.update({"font.size": 11, "axes.titlesize": 12, "axes.labelsize": 11})
    fig, axes = plt.subplots(2, 3, figsize=(16.5, 9.0), sharex=True, constrained_layout=True)
    pooled_by_k: dict[int, list[dict[str, str]]] = {}
    for row in pooled_gaps:
        pooled_by_k.setdefault(int(row["k"]), []).append(row)
    pooled_temperatures = sorted({float(row["T_K"]) for row in pooled_gaps})
    for ax, k in zip(axes.flat, sorted(pooled_by_k)):
        rows = sorted(pooled_by_k[k], key=lambda row: float(row["T_K"]))
        ax.plot([float(row["T_K"]) for row in rows],
                [float(row["delta_balanced_Fnorm_VN_minus_Mgi_eV"]) for row in rows],
                marker="o", linewidth=2.0, color="#225ea8")
        mgi_counts = {row["S"] for row in metrics if row["mechanism"] == "mgi" and int(row["k"]) == k}
        vn_counts = {row["S"] for row in metrics if row["mechanism"] == "vn" and int(row["k"]) == k}
        if len(mgi_counts) == 1 and len(vn_counts) == 1:
            ax.text(0.03, 0.04, f"Records {MGI_LABEL}/{VN_LABEL} = {next(iter(mgi_counts))}/{next(iter(vn_counts))}",
                    transform=ax.transAxes, fontsize=8, color="#444444")
        ax.axhline(0, color="#555555", linewidth=0.8)
        ax.set_title(f"Nominal Mg loading k={k}")
        ax.set_xlabel("Temperature (K)")
        ax.set_ylabel("Balanced gap (eV/cell)")
        ax.set_xticks(pooled_temperatures, [f"{temperature:g}" for temperature in pooled_temperatures])
        ax.grid(True, alpha=0.22)
    fig.suptitle(f"Balanced gap by temperature: {BALANCED_GAP}\nNegative favors {VN_LABEL}. Same nominal k, different compositions.")
    curve_path = output / "private_balanced_gap_temperature_curves.png"
    fig.savefig(curve_path, dpi=320, bbox_inches="tight")
    plt.close(fig)

    sensitivity = [row for row in tables["gap_sensitivity.csv"] if row["comparison"] == "leave_one_out_vs_full"]
    if not sensitivity:
        raise ValueError("gap_sensitivity.csv contains no precomputed leave-one-out rows")
    fig, axes = plt.subplots(2, 3, figsize=(16.5, 9.0), sharex=True, constrained_layout=True)
    colors = ("#4c78a8", "#f58518", "#54a24a")
    leave_one_out = sorted({row["from_ensemble"] for row in sensitivity
                            if row["to_ensemble"] == "pooled" and row["from_ensemble"] != "pooled"})
    sensitivity_temperatures = sorted({float(row["T_K"]) for row in sensitivity})
    for ax, k in zip(axes.flat, sorted({int(row["k"]) for row in sensitivity})):
        for cohort, color in zip(leave_one_out, colors):
            rows = sorted((row for row in sensitivity if int(row["k"]) == k and row["from_ensemble"] == cohort
                           and row["to_ensemble"] == "pooled"),
                          key=lambda row: float(row["T_K"]))
            if rows:
                ax.plot([float(row["T_K"]) for row in rows], [float(row["delta_Fnorm_gap_eV"]) for row in rows],
                        marker="o", linewidth=1.9, color=color, label=f"Omit {cohort.removeprefix('without_')}")
        ax.axhline(0, color="#555555", linewidth=0.8)
        ax.set_title(f"Nominal Mg loading k={k}")
        ax.set_xlabel("Temperature (K)")
        ax.set_ylabel("Change in balanced gap (eV/cell)")
        ax.set_xticks(sensitivity_temperatures, [f"{temperature:g}" for temperature in sensitivity_temperatures])
        ax.grid(True, alpha=0.22)
    if leave_one_out:
        axes.flat[0].legend(frameon=False, fontsize=8)
    fig.suptitle(f"Cohort sensitivity: stored gap shift (pooled minus leave-one-out)\nGap = {BALANCED_GAP}. Negative favors {VN_LABEL}.")
    sensitivity_path = output / "private_cohort_sensitivity.png"
    fig.savefig(sensitivity_path, dpi=320, bbox_inches="tight")
    plt.close(fig)

    # The raw file is not an input to this plotting command. Its hash is
    # recorded separately in the run manifest for provenance.
    manifest = {
        "scope": "precomputed aggregate plotting only",
        "input_sha256": {name: _sha256(path) for name, path in inputs.items()},
        "input_rows": {name: len(tables[name]) for name in tables},
        "outputs": [curve_path.name, sensitivity_path.name, "private_cohort_pooled_counts_ess.csv",
                    "private_signed_balanced_gaps.csv"],
        "exact_count_ess_rows": len(exact_rows),
        "signed_balanced_gap_rows": len(signed_gap_rows),
        "cohorts_in_count_table": sorted({row["ensemble"] for row in metrics if row["ensemble"] != "pooled"}),
        "values_recomputed": False,
        "gap_convention": "F_norm(VN) - F_norm(Mgi); negative favors VN; same nominal Mg loading k, not composition matched",
        "sample_measure": "equal_weight_finite_sample; ESS measures weight concentration, not independent sample count",
        "historical_eligibility": "historical relaxed-structure eligibility is retained as supplied",
    }
    _write_json(output / "private_aggregate_plot_manifest.json", manifest)
    return [curve_path, sensitivity_path, output / "private_cohort_pooled_counts_ess.csv",
            output / "private_signed_balanced_gaps.csv", output / "private_aggregate_plot_manifest.json"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ganmg showcase", description="Build the analysis-only Showcase v1 slice.")
    subparsers = parser.add_subparsers(dest="showcase_command", required=True)
    synthetic = subparsers.add_parser("synthetic", help="Run the fully synthetic public quickstart through ingest, derive, and sampled thermo.")
    synthetic.add_argument("--outdir", type=Path, required=True)
    synthetic.add_argument("--seed", type=int, default=2401)
    aggregate = subparsers.add_parser("plot-aggregates", help="Plot supplied aggregate CSVs without recalculating their values.")
    aggregate.add_argument("--ensemble-metrics", type=Path, required=True)
    aggregate.add_argument("--mechanism-gaps", type=Path, required=True)
    aggregate.add_argument("--group-sensitivity", type=Path, required=True)
    aggregate.add_argument("--gap-sensitivity", type=Path, required=True)
    aggregate.add_argument("--outdir", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.showcase_command == "synthetic":
        paths = run_synthetic(args.outdir, args.seed)
    else:
        paths = plot_precomputed_aggregates(args.ensemble_metrics, args.mechanism_gaps,
                                            args.group_sensitivity, args.gap_sensitivity, args.outdir)
    for path in paths:
        print(path)
    return 0

