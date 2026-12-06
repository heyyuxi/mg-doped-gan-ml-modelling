import math
from dataclasses import replace

import pytest

from gan_mg.science.thermo_kernel import (
    matched_k_gap,
    reference_subtracted_energy,
    summarize_sampled_energies,
)
from gan_mg.science.thermo_kernel import reference_subtracted_record
from gan_mg.phase51 import validate_record, ContractError


def test_reference_subtraction_is_balanced_and_signed():
    eg, em, target = -12.0, -24.0, 1.25
    for mechanism, k, ga, mg in (("Mgi", 2, 176, 6), ("VN", 2, 174, 6)):
        raw = target + ga*eg + (mg/3)*em
        assert reference_subtracted_energy(raw, mechanism, k, eg, em) == pytest.approx(target)
    samples = {"Mgi": [0.1, 0.2], "VN": [0.4, 0.5]}
    gap = matched_k_gap(samples, 300, k_by_mechanism={"Mgi": 2, "VN": 2},
                        protocol_by_mechanism={"Mgi": "p", "VN": "p"})
    assert gap < 0  # explicit Mgi minus VN


def test_total_energy_exchange_identity_and_mg3n2_cancellation():
    eg, em, k, mgi_mix, vn_mix = -10.0, -20.0, 2, 1.25, 1.75
    mgi_total = mgi_mix + (180-2*k)*eg + k*em
    vn_total = vn_mix + (180-3*k)*eg + k*em
    corrected_mgi = reference_subtracted_energy(mgi_total, "Mgi", k, eg, em)
    corrected_vn = reference_subtracted_energy(vn_total, "VN", k, eg, em)
    assert corrected_mgi - corrected_vn == pytest.approx((mgi_total-vn_total)-k*eg)
    assert corrected_mgi - corrected_vn == pytest.approx(mgi_mix-vn_mix)


def test_high_temperature_normalized_free_energy_avoids_cancellation():
    for vals, expected in (([7.0, 7.0], 7.0), ([0.0, 2.0], 1.0)):
        result = summarize_sampled_energies(vals, 1e22)
        assert result.F_norm_eV == pytest.approx(expected, abs=1e-12)
        assert all(math.isfinite(x) for x in (result.F_sum_eV, result.F_norm_eV,
                                               result.weighted_U_eV, result.entropy_eV_per_K,
                                               result.effective_sample_size))
    a = summarize_sampled_energies([7.0, 7.0], 1e22)
    b = summarize_sampled_energies([0.0, 2.0], 1e22)
    assert a.F_norm_eV == pytest.approx(7.0)
    assert b.F_norm_eV == pytest.approx(1.0)
    assert summarize_sampled_energies([1e9, 1e9+0.01], 300).F_norm_eV-1e9 == pytest.approx(
        summarize_sampled_energies([0.0, 0.01], 300).F_norm_eV, abs=2e-7)
    assert summarize_sampled_energies([0.0, 1e6], 1e-100).weights == (1.0, 0.0)


@pytest.mark.parametrize("mechanism,k", [("Mgi", 91), ("VN", 61), ("other", 1)])
def test_reference_subtraction_rejects_invalid_composition(mechanism, k):
    with pytest.raises(ValueError):
        reference_subtracted_energy(1.0, mechanism, k, -12.0, -24.0)


def test_sample_count_normalization_and_order_invariance():
    one = summarize_sampled_energies([0.0], 300)
    two = summarize_sampled_energies([0.0, 0.0], 300)
    assert one.F_sum_eV == pytest.approx(0)
    assert two.F_sum_eV == pytest.approx(-8.617333262145e-5*300*math.log(2))
    assert one.F_norm_eV == pytest.approx(two.F_norm_eV)
    a = summarize_sampled_energies([0.0, 0.01, 0.2], 298.15)
    b = summarize_sampled_energies([0.2, 0.0, 0.01], 298.15)
    assert a.F_sum_eV == pytest.approx(b.F_sum_eV)
    assert a.F_norm_eV == pytest.approx(b.F_norm_eV)
    assert a.weighted_U_eV == pytest.approx(b.weighted_U_eV)
    assert a.effective_sample_size == pytest.approx(b.effective_sample_size)
    assert sorted(a.weights) == pytest.approx(sorted(b.weights))
    shifted = summarize_sampled_energies([1e9, 1e9+0.01], 300)
    relative = summarize_sampled_energies([0.0, 0.01], 300)
    assert shifted.F_sum_eV-1e9 == pytest.approx(relative.F_sum_eV, abs=2e-7)
    assert shifted.weighted_U_eV-1e9 == pytest.approx(relative.weighted_U_eV, abs=2e-7)


def test_zero_temperature_degeneracy_and_low_high_temperature_stability():
    zero = summarize_sampled_energies([1.0, 1.0, 2.0], 0)
    assert zero.F_sum_eV == zero.F_norm_eV == zero.weighted_U_eV == 1.0
    assert zero.effective_sample_size == 2
    assert zero.max_weight == 0.5
    assert zero.entropy_eV_per_K == pytest.approx(8.617333262145e-5*math.log(2))
    assert math.isfinite(summarize_sampled_energies([0.0, 1.0], 1e-100).F_norm_eV)
    assert math.isfinite(summarize_sampled_energies([0.0, 1.0], 1e100).F_norm_eV)


@pytest.mark.parametrize("energies,temp", [([], 300), ([math.nan], 300), ([math.inf], 300), ([0], -1), ([0], math.inf), ([10**1000], 300), ([0], 10**1000), ([-1e308, 1e308], 300)])
def test_invalid_inputs_are_rejected(energies, temp):
    with pytest.raises(ValueError):
        summarize_sampled_energies(energies, temp)


def test_matched_comparison_rejects_k_and_protocol_mismatch():
    samples = {"Mgi": [0.0], "VN": [0.1]}
    with pytest.raises(ValueError, match="matched k"):
        matched_k_gap(samples, 300, k_by_mechanism={"Mgi": 1, "VN": 2}, protocol_by_mechanism={"Mgi": "p", "VN": "p"})
    with pytest.raises(ValueError, match="protocol"):
        matched_k_gap(samples, 300, k_by_mechanism={"Mgi": 1, "VN": 1}, protocol_by_mechanism={"Mgi": "p", "VN": "q"})
    for invalid in (True, 1.0, 0, 61, 1_000_001):
        with pytest.raises(ValueError, match="k"):
            matched_k_gap(samples, 300, k_by_mechanism={"Mgi": invalid, "VN": 1}, protocol_by_mechanism={"Mgi": "p", "VN": "p"})
    for invalid in ("", "   ", None):
        with pytest.raises(ValueError, match="protocol"):
            matched_k_gap(samples, 300, k_by_mechanism={"Mgi": 1, "VN": 1}, protocol_by_mechanism={"Mgi": invalid, "VN": "p"})
    with pytest.raises(ValueError, match="reference"):
        matched_k_gap(samples, 300, k_by_mechanism={"Mgi": 1, "VN": 1}, protocol_by_mechanism={"Mgi": "p", "VN": "p"}, reference_id_by_mechanism={"Mgi": "a", "VN": "b"})


def test_record_backed_reference_math_revalidates_counts_without_eligibility():
    data = {"schema_version":1,"scoped_id":"x","cohort":"x","role":"relaxed_geometry_single_point",
            "mechanism":"mgi","k":1,"sample":1,"source_sha256":"a"*64,"energy":-100.0,
            "energy_unit":"eV/cell","counts":{"Ga":178,"Mg":3,"N":180},
            "nominal_mg_over_180":3/180,"actual_mg_over_cations":3/181,"reference_id":"r",
            "reference_sha256":"b"*64,"reference_energy_unit":"eV/FU",
            "reference_energies_eV_per_fu":{"GaN":-10.0,"Mg3N2":-20.0},"checkpoint_sha256":"c"*64,
            "protocol_id":"p","execution_state":"committed","physical_convergence":"unknown",
            "identity_policy":"cohort-mechanism-k-sample-v1","identity_key":"x|mgi|k1|sample1"}
    record = validate_record(data)
    assert math.isfinite(reference_subtracted_record(record))
    assert record.scientific_eligible is False
    with pytest.raises(ValueError, match="disagree"):
        reference_subtracted_record(replace(record, counts={"Ga":177,"Mg":3,"N":180}))
    data["counts"]["Ga"] -= 1
    with pytest.raises(ContractError):
        validate_record(data)


def test_legacy_thermo_contract_remains_compatible_with_shared_logsumexp():
    from gan_mg.science.thermo import boltzmann_thermo_from_energies
    legacy = boltzmann_thermo_from_energies([0.0, 0.0], 300.0)
    assert legacy.partition_function == pytest.approx(2.0)
    assert legacy.free_energy_mix_eV == pytest.approx(-8.617333262e-5*300.0*math.log(2.0))
    assert legacy.mixing_energy_avg_eV == 0.0


def test_extreme_low_temperature_gap_underflows_weight_without_overflow_exception():
    result = summarize_sampled_energies([0.0, 1e308], 1e-300)
    assert result.weights == (1.0, 0.0)
    assert result.F_norm_eV == pytest.approx(8.617333262145e-5*1e-300*math.log(2.0))


@pytest.mark.parametrize("temperature", [0.0, 300.0])
def test_representable_mean_of_large_equal_energies_does_not_overflow(temperature):
    result = summarize_sampled_energies([1e308, 1e308], temperature)
    assert result.arithmetic_mean_eV == 1e308
    assert all(math.isfinite(x) for x in (result.F_sum_eV, result.F_norm_eV,
                                          result.weighted_U_eV, result.arithmetic_mean_eV))


def test_matched_gap_rejects_nonfinite_derived_difference():
    with pytest.raises(ValueError, match="gap"):
        matched_k_gap({"Mgi": [1e308], "VN": [-1e308]}, 0.0,
                      k_by_mechanism={"Mgi":1,"VN":1},
                      protocol_by_mechanism={"Mgi":"p","VN":"p"})
