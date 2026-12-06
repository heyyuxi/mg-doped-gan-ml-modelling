"""Strict sampled thermodynamic kernels; results describe only supplied finite samples."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping, Sequence

from gan_mg.phase51 import Phase51Record, validate_record
from gan_mg.science._thermo_math import logsumexp


# The legacy CSV path retains its historical constant and output behavior.
K_B_EV_PER_K = 8.617333262145e-5


@dataclass(frozen=True)
class SampledThermo:
    temperature_K: float
    sample_count: int
    F_sum_eV: float
    F_norm_eV: float
    weighted_U_eV: float
    arithmetic_mean_eV: float
    entropy_eV_per_K: float | None
    effective_sample_size: float
    max_weight: float
    weights: tuple[float, ...]


def reference_subtracted_energy(
    energy_eV_cell: float, mechanism: str, k: int,
    E_GaN_eV_per_fu: float, E_Mg3N2_eV_per_fu: float,
) -> float:
    """Subtract balanced GaN/Mg3N2 references for valid Mgi/VN atom counts."""
    vals = (energy_eV_cell, E_GaN_eV_per_fu, E_Mg3N2_eV_per_fu)
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not _is_finite(v) for v in vals):
        raise ValueError("energy and reference values must be finite numbers")
    if type(k) is not int or not 1 <= k <= 1_000_000:
        raise ValueError("k must be an integer from 1 through 1,000,000")
    if mechanism == "Mgi":
        ga, mg, nitrogen = 180 - 2*k, 3*k, 180
    elif mechanism == "VN":
        ga, mg, nitrogen = 180 - 3*k, 3*k, 180-k
    else:
        raise ValueError("mechanism must be 'Mgi' or 'VN'")
    return _balanced_reference_subtraction(energy_eV_cell, {"Ga":ga, "Mg":mg, "N":nitrogen},
                                          E_GaN_eV_per_fu, E_Mg3N2_eV_per_fu)


def _balanced_reference_subtraction(energy: float, counts: Mapping[str, int], eg: float, em: float) -> float:
    """Apply the shared atom-balanced GaN/Mg3N2 subtraction to exact counts."""
    if set(counts) != {"Ga", "Mg", "N"} or any(type(counts[x]) is not int or counts[x] < 0 for x in ("Ga", "Mg", "N")):
        raise ValueError("reference subtraction requires exact nonnegative integer Ga/Mg/N counts")
    ga, mg, nitrogen = counts["Ga"], counts["Mg"], counts["N"]
    if mg % 3 or nitrogen != ga + 2*(mg//3):
        raise ValueError("reference subtraction requires an atom-balanced composition")
    try:
        result = math.fsum((float(energy), -ga*float(eg), -(mg/3.0)*float(em)))
    except OverflowError:
        raise ValueError("reference subtraction exceeds numerical support") from None
    if not math.isfinite(result):
        raise ValueError("reference-subtracted energy is non-finite")
    return result


def _is_finite(value: int | float) -> bool:
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def reference_subtracted_record(record: Phase51Record) -> float:
    """Evaluate a schema-valid record's declared composition; no eligibility is inferred."""
    if not isinstance(record, Phase51Record):
        raise ValueError("record must be a validated record object")
    # Revalidate serialized content so record-backed maths cannot bypass the schema boundary.
    validated = validate_record(record.to_dict())
    if (record.mechanism != validated.mechanism or record.k != validated.k or
            dict(record.counts) != dict(validated.counts) or record.energy_eV_cell != validated.energy_eV_cell or
            record.reference_id != validated.reference_id or record.reference_sha256 != validated.reference_sha256 or
            dict(record.reference_energies_eV_per_fu) != dict(validated.reference_energies_eV_per_fu) or
            record.protocol_id != validated.protocol_id):
        raise ValueError("record fields disagree with its validated source mapping")
    refs = validated.reference_energies_eV_per_fu
    return _balanced_reference_subtraction(validated.energy_eV_cell, validated.counts,
                                           refs["GaN"], refs["Mg3N2"])


def _arithmetic_mean(values: Sequence[float]) -> float:
    """Sum divided terms to avoid intermediate overflow when the mean is representable."""
    count = len(values)
    try:
        return math.fsum(value / count for value in values)
    except OverflowError:
        raise ValueError("arithmetic mean exceeds numerical support") from None


def summarize_sampled_energies(energies_eV: Sequence[float], temperature_K: float) -> SampledThermo:
    """Finite-sample log-sum thermodynamics; no equilibrium or physical entropy claim."""
    if isinstance(temperature_K, bool) or not isinstance(temperature_K, (int, float)) or not _is_finite(temperature_K) or temperature_K < 0:
        raise ValueError("temperature_K must be finite and >= 0")
    if not energies_eV:
        raise ValueError("energies_eV must be non-empty")
    if any(isinstance(e, bool) or not isinstance(e, (int, float)) or not _is_finite(e) for e in energies_eV):
        raise ValueError("energies_eV must contain only finite numbers")
    values = [float(e) for e in energies_eV]
    n = len(values)
    low = min(values)
    if temperature_K == 0:
        tied = sum(e == low for e in values)
        weights = tuple((1.0/tied if e == low else 0.0) for e in values)
        entropy = K_B_EV_PER_K * math.log(tied)
        return SampledThermo(0.0, n, low, low, low, _arithmetic_mean(values), entropy,
                             float(tied), 1.0/tied, weights)
    try:
        kt = K_B_EV_PER_K * float(temperature_K)
    except OverflowError:
        raise ValueError("temperature is outside the numerically supported range") from None
    if not math.isfinite(kt) or kt <= 0:
        raise ValueError("temperature is outside the numerically supported range")
    try:
        deltas = [e-low for e in values]
    except OverflowError:
        raise ValueError("energy range exceeds numerical support") from None
    if any(not math.isfinite(d) for d in deltas):
        raise ValueError("energy range exceeds numerical support")
    exponents = [-(d/kt) for d in deltas]
    if any(math.isnan(x) or x == math.inf for x in exponents):
        raise ValueError("temperature/energy range exceeds numerical support")
    scaled = [math.exp(x) for x in exponents]
    z = math.fsum(scaled)
    weights = tuple(w/z for w in scaled)
    log_z = logsumexp(exponents)
    # Calculate log(mean(exp(x))) directly: adding log(n) back to log(sum)
    # loses all low-order information when the distribution is nearly uniform.
    if math.isfinite(min(exponents)) and max(exponents) - min(exponents) < 0.5:
        mean_expm1 = math.fsum(math.expm1(x) for x in exponents) / n
        log_mean = math.log1p(mean_expm1)
    else:
        log_mean = log_z - math.log(n)
    fsum = low - kt*log_z
    fnorm = low - kt*log_mean
    weighted_delta = math.fsum(w*d for w,d in zip(weights, deltas))
    u = low + weighted_delta
    entropy = (weighted_delta + kt*log_z)/float(temperature_K)
    ess = 1.0/math.fsum(w*w for w in weights)
    if not all(_is_finite(v) for v in (fsum, fnorm, u, entropy, ess)):
        raise ValueError("thermodynamic calculation produced a non-finite result")
    return SampledThermo(float(temperature_K), n, fsum, fnorm, u,
                         _arithmetic_mean(values), entropy, ess, max(weights), weights)


def matched_k_gap(
    samples: Mapping[str, Sequence[float]], temperature_K: float, *,
    k_by_mechanism: Mapping[str, int], protocol_by_mechanism: Mapping[str, str],
    reference_id_by_mechanism: Mapping[str, str] | None = None,
    reference_sha256_by_mechanism: Mapping[str, str] | None = None,
    reference_energies_by_mechanism: Mapping[str, Mapping[str, float]] | None = None,
) -> float:
    """Return sampled F_norm(Mgi)-F_norm(VN) only for identical k and protocol."""
    if set(samples) != {"Mgi", "VN"} or set(k_by_mechanism) != {"Mgi", "VN"} or set(protocol_by_mechanism) != {"Mgi", "VN"}:
        raise ValueError("exactly Mgi and VN inputs are required")
    for mechanism in ("Mgi", "VN"):
        k = k_by_mechanism[mechanism]
        if type(k) is not int or not 1 <= k <= 60:
            raise ValueError("matched k must be an integer in the shared Mgi/VN composition range 1..60")
        protocol = protocol_by_mechanism[mechanism]
        if type(protocol) is not str or not protocol.strip():
            raise ValueError("protocol identity must be a non-empty string")
    if k_by_mechanism["Mgi"] != k_by_mechanism["VN"]:
        raise ValueError("mechanism comparison requires matched k")
    if protocol_by_mechanism["Mgi"].strip() != protocol_by_mechanism["VN"].strip():
        raise ValueError("mechanism comparison requires a shared non-empty protocol")
    for identity, label in ((reference_id_by_mechanism, "reference identity"),
                            (reference_sha256_by_mechanism, "reference digest")):
        if identity is not None:
            if set(identity) != {"Mgi", "VN"} or any(type(identity[m]) is not str or not identity[m].strip() for m in ("Mgi", "VN")) or identity["Mgi"].strip() != identity["VN"].strip():
                raise ValueError(f"mechanism comparison requires a shared {label}")
    if reference_energies_by_mechanism is not None:
        if set(reference_energies_by_mechanism) != {"Mgi", "VN"}:
            raise ValueError("both mechanisms require reference energies")
        refs = [reference_energies_by_mechanism[m] for m in ("Mgi", "VN")]
        if any(set(r) != {"GaN", "Mg3N2"} or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not _is_finite(v) for v in r.values()) for r in refs) or refs[0] != refs[1]:
            raise ValueError("mechanism comparison requires identical finite reference energies")
    mgi = summarize_sampled_energies(samples["Mgi"], temperature_K)
    vn = summarize_sampled_energies(samples["VN"], temperature_K)
    gap = mgi.F_norm_eV - vn.F_norm_eV
    if not _is_finite(gap):
        raise ValueError("matched-k free-energy gap exceeds finite numerical support")
    return gap
