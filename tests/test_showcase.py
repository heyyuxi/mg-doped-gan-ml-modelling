import csv
import json
from pathlib import Path

import pytest

from gan_mg.showcase import plot_precomputed_aggregates
from gan_mg.raw_showcase import RAW, REF, analyze, read_inputs, synthetic_bundle


def _write(path: Path, columns: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def test_private_aggregate_outputs_exact_cohort_counts_and_signed_gaps(tmp_path: Path) -> None:
    source = tmp_path / "approved"
    source.mkdir()
    output = source / "showcase-v1"
    metrics_columns = ["ensemble", "mechanism", "k", "T_K", "S", "ESS", "top1_weight"]
    metric_rows = [
        {"ensemble": cohort, "mechanism": mechanism, "k": 1, "T_K": 298.15,
         "S": count, "ESS": count / 2, "top1_weight": 0.25}
        for cohort, count in (("July1", 10), ("July2", 11), ("July3", 12), ("pooled", 33))
        for mechanism in ("mgi", "vn")
    ]
    _write(source / "ensemble_metrics.csv", metrics_columns, metric_rows)
    gap_columns = ["ensemble", "k", "T_K", "delta_balanced_Fnorm_VN_minus_Mgi_eV",
                   "lower_Fnorm_mechanism", "GaN_exchange_FU_to_reservoir"]
    gap = {"ensemble": "pooled", "k": 1, "T_K": 298.15,
           "delta_balanced_Fnorm_VN_minus_Mgi_eV": -0.125,
           "lower_Fnorm_mechanism": "vn", "GaN_exchange_FU_to_reservoir": 0.01}
    _write(source / "mechanism_gaps.csv", gap_columns, [gap])
    group_columns = ["comparison", "from_ensemble", "to_ensemble", "T_K", "mechanism", "k",
                     "from_S", "to_S", "delta_Fnorm_eV", "delta_ESS"]
    _write(source / "group_sensitivity.csv", group_columns, [{
        "comparison": "leave_one_out_vs_full", "from_ensemble": "without_July1", "to_ensemble": "pooled",
        "T_K": 298.15, "mechanism": "mgi", "k": 1, "from_S": 20, "to_S": 33,
        "delta_Fnorm_eV": 0.01, "delta_ESS": 2,
    }])
    gap_sensitivity_columns = ["comparison", "from_ensemble", "to_ensemble", "T_K", "k",
                               "delta_Fnorm_gap_eV", "lower_Fnorm_from", "lower_Fnorm_to"]
    _write(source / "gap_sensitivity.csv", gap_sensitivity_columns, [{
        "comparison": "leave_one_out_vs_full", "from_ensemble": "without_July1", "to_ensemble": "pooled",
        "T_K": 298.15, "k": 1, "delta_Fnorm_gap_eV": -0.02,
        "lower_Fnorm_from": "mgi", "lower_Fnorm_to": "vn",
    }])

    paths = plot_precomputed_aggregates(source / "ensemble_metrics.csv", source / "mechanism_gaps.csv",
                                        source / "group_sensitivity.csv", source / "gap_sensitivity.csv", output)

    assert {path.name for path in paths} == {
        "private_balanced_gap_temperature_curves.png", "private_cohort_sensitivity.png",
        "private_cohort_pooled_counts_ess.csv", "private_signed_balanced_gaps.csv",
        "private_aggregate_plot_manifest.json",
    }
    with (output / "private_cohort_pooled_counts_ess.csv").open(encoding="utf-8", newline="") as stream:
        counts = list(csv.DictReader(stream))
    assert {row["ensemble"] for row in counts} == {"July1", "July2", "July3", "pooled"}
    assert len(counts) == 8
    with (output / "private_signed_balanced_gaps.csv").open(encoding="utf-8", newline="") as stream:
        gaps = list(csv.DictReader(stream))
    assert gaps[0]["delta_balanced_Fnorm_VN_minus_Mgi_eV"] == "-0.125"
    manifest = json.loads((output / "private_aggregate_plot_manifest.json").read_text(encoding="utf-8"))
    assert manifest["values_recomputed"] is False
    assert manifest["exact_count_ess_rows"] == 8
    assert manifest["gap_convention"].startswith("F_norm(VN) - F_norm(Mgi)")


def test_raw_csv_entrypoint_calculates_and_plots_from_total_energies(tmp_path: Path) -> None:
    raw, refs = synthetic_bundle(tmp_path, seed=7)
    inputs, _ = read_inputs(raw, refs)
    assert inputs[0]["nominal_mg_percent"] == 100 * 3 / 180
    assert inputs[0]["actual_mg_cation_percent"] == 100 * inputs[0]["Mg"] / (
        inputs[0]["Ga"] + inputs[0]["Mg"])
    out = tmp_path / "results"
    cohort_order = ("synthetic_C", "synthetic_A", "synthetic_B")
    paths = analyze(raw, refs, out, chronological_cohorts=cohort_order)
    with (out / "group_sensitivity.csv").open(encoding="utf-8", newline="") as f:
        chronological = {(r["from_ensemble"], r["to_ensemble"]) for r in csv.DictReader(f)
                         if r["comparison"] == "chronological"}
    assert chronological == {
        ("synthetic_C", "without_synthetic_B"),
        ("synthetic_C", "pooled"),
        ("without_synthetic_B", "pooled"),
    }
    with (out / "mixing_energies.csv").open(encoding="utf-8", newline="") as f:
        first = next(csv.DictReader(f))
    assert float(first["nominal_mg_percent"]) == inputs[0]["nominal_mg_percent"]
    assert float(first["actual_mg_cation_percent"]) == inputs[0]["actual_mg_cation_percent"]
    assert {p.name for p in paths if p.suffix == ".png"} == {
        "pooled_fnorm_vs_nominal_mg.png", "pooled_signed_gap_vs_nominal_mg.png", "pooled_cohort_sensitivity.png"}
    with (out / "ensemble_metrics.csv").open(encoding="utf-8", newline="") as f:
        metrics = list(csv.DictReader(f))
    assert len(metrics) == 7 * 12 * 5
    manifest = json.loads((out / "showcase_manifest.json").read_text(encoding="utf-8"))
    assert manifest["rows"] == 3 * 2 * 6 * 12
    assert "180 parent cation sites" in manifest["denominator"]
    with (out / "mechanism_gaps.csv").open(encoding="utf-8", newline="") as f:
        gaps = list(csv.DictReader(f))
    assert len(gaps) == 7 * 6 * 5
    first_gap = gaps[0]
    assert abs(float(first_gap["delta_balanced_Fnorm_VN_minus_Mgi_eV"])
               - float(first_gap["delta_raw_Fnorm_VN_minus_Mgi_eV"])
               - float(first_gap["GaN_exchange_added_to_raw_gap_eV"])) < 1e-12


def test_raw_csv_rejects_bad_exact_composition_and_ineligible_history(tmp_path: Path) -> None:
    raw, refs = synthetic_bundle(tmp_path, seed=11)
    with raw.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    rows[0]["Ga_atoms"] = "177"
    _write(raw, list(RAW), rows)
    try:
        analyze(raw, refs, tmp_path / "bad-composition")
    except ValueError as exc:
        assert "exact composition" in str(exc)
    else:
        raise AssertionError("mismatched composition was accepted")
    raw, refs = synthetic_bundle(tmp_path / "second", seed=12)
    with raw.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    rows[0]["eligibility"] = "physical_convergence_verified"
    _write(raw, list(RAW), rows)
    try:
        analyze(raw, refs, tmp_path / "ineligible")
    except ValueError as exc:
        assert "explicitly eligible" in str(exc)
    else:
        raise AssertionError("ineligible historical row was accepted")

@pytest.mark.parametrize(
    ("variant", "message"),
    [("reserved", "reserved cohort"), ("short", "column count"),
     ("stratum", "missing stratum"), ("temperature", "unique"),
     ("chronology", "three distinct cohorts"), ("overlap", "overlaps an input")],
)
def test_raw_csv_fails_before_writing_results(tmp_path: Path, variant: str, message: str) -> None:
    raw, refs = synthetic_bundle(tmp_path / "inputs")
    out = tmp_path / "results"
    temperatures = (100.0,)
    chronology = ()
    if variant in {"reserved", "stratum"}:
        with raw.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        if variant == "reserved":
            rows[0]["cohort"] = "top1"
        else:
            rows = [r for r in rows if (r["cohort"], r["mechanism"], r["k_nominal"])
                    != ("synthetic_A", "mgi", "1")]
        _write(raw, list(RAW), rows)
    elif variant == "short":
        lines = refs.read_text(encoding="utf-8").splitlines()
        refs.write_text(lines[0] + "\n" + lines[1].rsplit(",", 1)[0] + "\n", encoding="utf-8")
    elif variant == "temperature":
        temperatures = (100.0, 100.0)
    elif variant == "chronology":
        chronology = ("synthetic_A", "synthetic_A", "synthetic_C")
    elif variant == "overlap":
        out = raw.parent
        raw = raw.rename(out / "mixing_energies.csv")
    before = raw.read_bytes()
    with pytest.raises(ValueError, match=message):
        analyze(raw, refs, out, temperatures, chronological_cohorts=chronology)
    assert raw.read_bytes() == before
    assert not (out / "ensemble_metrics.csv").exists()
