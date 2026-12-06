"""Strict record validation; legacy CSV paths remain separate."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import hashlib
import json
import math
from copy import deepcopy
from types import MappingProxyType
import re
from typing import Any, Mapping


class RejectReason(str, Enum):
    MISSING = "missing_required_evidence"
    INVALID_COUNT = "invalid_integer_count"
    FRACTION = "fraction_disagreement"
    COMPOSITION = "composition_mismatch"
    NONFINITE = "nonfinite_value"
    IDENTITY = "identity_conflict"
    REFERENCE = "reference_mismatch"
    DIGEST = "invalid_content_digest"
    UNIT = "invalid_energy_unit"
    PATH = "unsafe_manifest_path"
    CONVERGENCE = "unknown_physical_convergence"
    TYPE = "invalid_json_type"


class ContractError(ValueError):
    def __init__(self, reason: RejectReason):
        self.reason = reason
        super().__init__(reason.value)


class ExecutionState(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMMITTED = "committed"
    REJECTED = "rejected"
    PAUSED = "paused"
    FAILED = "failed"


class PhysicalConvergence(str, Enum):
    UNKNOWN = "unknown"
    UNASSESSED = "unassessed"
    MET = "criteria_met"
    UNMET = "criteria_unmet"
    INAPPLICABLE = "inapplicable"


@dataclass(frozen=True)
class Phase51Record:
    schema_version: int
    scoped_id: str
    cohort: str
    role: str
    mechanism: str
    k: int
    sample: int
    source_sha256: str
    energy_eV_cell: float
    counts: Mapping[str, int]
    nominal_mg_over_180: float
    actual_mg_over_cations: float
    reference_id: str
    reference_sha256: str
    reference_energies_eV_per_fu: Mapping[str, float]
    checkpoint_sha256: str
    protocol_id: str
    execution_state: ExecutionState
    physical_convergence: PhysicalConvergence
    original: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Return the schema wire object (source fields at top level)."""
        return _thaw(self.original)

    @property
    def analysis_eligible(self) -> bool:
        """Whether execution committed; this does not attest scientific validity."""
        return self.execution_state is ExecutionState.COMMITTED

    @property
    def scientific_eligible(self) -> bool:
        """V1 has no trusted verifier, so declarations cannot establish eligibility."""
        return False


def _freeze(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({k: _freeze(v) for k, v in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(v) for v in value)
    return value


def _thaw(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {k: _thaw(v) for k, v in value.items()}
    if isinstance(value, tuple):
        return [_thaw(v) for v in value]
    return value


def _json_value(value: Any) -> bool:
    if value is None or type(value) in (str, bool, int):
        return True
    if type(value) is float:
        return True
    if type(value) is list:
        return all(_json_value(v) for v in value)
    if type(value) is dict:
        return all(type(k) is str and _json_value(v) for k, v in value.items())
    return False


def _finite_number(value: Any) -> bool:
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _finite_json(value: Any) -> bool:
    if type(value) is float:
        return math.isfinite(value)
    if type(value) is list:
        return all(_finite_json(v) for v in value)
    if type(value) is dict:
        return all(_finite_json(v) for v in value.values())
    return True


def _required(data: Mapping[str, Any], key: str) -> Any:
    if key not in data or data[key] is None or data[key] == "":
        raise ContractError(RejectReason.MISSING)
    return data[key]


def _digest(value: Any) -> str:
    if type(value) is not str:
        raise ContractError(RejectReason.DIGEST)
    if len(value) != 64 or any(c not in "0123456789abcdef" for c in value.lower()):
        raise ContractError(RejectReason.DIGEST)
    return value.lower()


def validate_record(data: Mapping[str, Any]) -> Phase51Record:
    """Validate strict schema v1 input while retaining the original mapping."""
    required = ("schema_version", "scoped_id", "cohort", "role", "mechanism", "k", "sample",
                "source_sha256", "energy", "energy_unit", "counts", "nominal_mg_over_180",
                "actual_mg_over_cations", "reference_id", "reference_sha256",
                "reference_energy_unit", "reference_energies_eV_per_fu", "checkpoint_sha256",
                "protocol_id", "execution_state", "physical_convergence", "identity_policy", "identity_key")
    if type(data) is not dict or not _json_value(data):
        raise ContractError(RejectReason.TYPE)
    known = set(required) | {"convergence_evidence", "verified_convergence", "source_path", "reference_path", "checkpoint_path"}
    if any(key not in known and not key.startswith("x-") for key in data):
        raise ContractError(RejectReason.IDENTITY)
    # Byte verification is an ingestion result and cannot be asserted by an untrusted record.
    if "reference_bytes_verified" in data or "checkpoint_bytes_verified" in data:
        raise ContractError(RejectReason.IDENTITY)
    if not _finite_json(data):
        raise ContractError(RejectReason.NONFINITE)
    for key in required:
        _required(data, key)
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise ContractError(RejectReason.MISSING)
    counts = data["counts"]
    if type(counts) is not dict or set(counts) != {"Ga", "Mg", "N"} or any(type(counts[x]) is not int or counts[x] < 0 or counts[x] > 1000000 for x in ("Ga", "Mg", "N")):
        raise ContractError(RejectReason.INVALID_COUNT)
    ga, mg, nitrogen = counts["Ga"], counts["Mg"], counts["N"]
    if ga + mg == 0:
        raise ContractError(RejectReason.INVALID_COUNT)
    nominal = data["nominal_mg_over_180"]
    actual = data["actual_mg_over_cations"]
    if any(type(v) not in (int, float) for v in (nominal, actual)):
        raise ContractError(RejectReason.TYPE)
    if not all(_finite_number(v) for v in (nominal, actual)):
        raise ContractError(RejectReason.NONFINITE)
    if not math.isclose(nominal, mg / 180, rel_tol=0, abs_tol=1e-12) or not math.isclose(actual, mg / (ga + mg), rel_tol=0, abs_tol=1e-12):
        raise ContractError(RejectReason.FRACTION)
    mechanism, k = data["mechanism"], data["k"]
    if type(mechanism) is not str or type(k) is not int or k < 1 or k > 1000000:
        raise ContractError(RejectReason.INVALID_COUNT)
    if type(data["sample"]) is not int or data["sample"] < 1 or data["sample"] > 1000000:
        raise ContractError(RejectReason.INVALID_COUNT)
    if mechanism == "mgi":
        expected = (180 - 2 * k, 3 * k, 180)
    elif mechanism == "vn":
        expected = (180 - 3 * k, 3 * k, 180 - k)
    else:
        raise ContractError(RejectReason.COMPOSITION)
    if (ga, mg, nitrogen) != expected:
        raise ContractError(RejectReason.COMPOSITION)
    if mg % 3 or nitrogen != ga + 2 * (mg // 3):
        raise ContractError(RejectReason.COMPOSITION)
    if data["energy_unit"] != "eV/cell":
        raise ContractError(RejectReason.UNIT)
    energy = data["energy"]
    if type(energy) not in (int, float):
        raise ContractError(RejectReason.TYPE)
    if not _finite_number(energy):
        raise ContractError(RejectReason.NONFINITE)
    refs = data["reference_energies_eV_per_fu"]
    if data["reference_energy_unit"] != "eV/FU":
        raise ContractError(RejectReason.UNIT)
    if type(refs) is not dict or set(refs) != {"GaN", "Mg3N2"}:
        raise ContractError(RejectReason.MISSING)
    if any(type(v) not in (int, float) for v in refs.values()):
        raise ContractError(RejectReason.TYPE)
    if any(not _finite_number(v) for v in refs.values()):
        raise ContractError(RejectReason.NONFINITE)
    for key in ("reference_sha256", "checkpoint_sha256", "source_sha256"):
        _digest(data[key])
    if not all(type(data[x]) is str and data[x].strip() for x in ("scoped_id", "cohort", "role", "reference_id", "protocol_id")):
        raise ContractError(RejectReason.MISSING)
    expected_identity_key = f"{data['cohort']}|{mechanism}|k{k}|sample{data['sample']}"
    if data["identity_policy"] != "cohort-mechanism-k-sample-v1" or data["identity_key"] != expected_identity_key:
        raise ContractError(RejectReason.IDENTITY)
    if data["role"] not in {"relaxed_geometry_single_point", "archived_relaxed_geometry_single_point", "unrelaxed_geometry_single_point", "reference_single_point"}:
        raise ContractError(RejectReason.IDENTITY)
    if type(data["execution_state"]) is not str or type(data["physical_convergence"]) is not str:
        raise ContractError(RejectReason.TYPE)
    try:
        execution = ExecutionState(data["execution_state"])
        convergence = PhysicalConvergence(data["physical_convergence"])
    except ValueError:
        raise ContractError(RejectReason.MISSING) from None
    evidence = data.get("convergence_evidence")
    if convergence in (PhysicalConvergence.MET, PhysicalConvergence.UNMET):
        if type(evidence) is not dict or set(evidence) != {"criterion", "threshold", "observed", "units", "path", "sha256"}:
            raise ContractError(RejectReason.CONVERGENCE)
        if (type(evidence["criterion"]) is not str or not evidence["criterion"].strip() or
            not _finite_number(evidence["threshold"]) or not _finite_number(evidence["observed"]) or
            type(evidence["units"]) is not str or not evidence["units"].strip()):
            raise ContractError(RejectReason.CONVERGENCE)
        # V1 defines force_max as a maximum residual: convergence requires observed <= threshold.
        # Other criteria remain declarations only because this boundary has no trusted verifier.
        if evidence["criterion"] == "force_max":
            if (evidence["units"] != "eV/angstrom" or evidence["threshold"] < 0
                    or evidence["observed"] < 0):
                raise ContractError(RejectReason.CONVERGENCE)
            meets = evidence["observed"] <= evidence["threshold"]
            if meets != (convergence is PhysicalConvergence.MET):
                raise ContractError(RejectReason.CONVERGENCE)
        portable_manifest_path(evidence["path"])
        _digest(evidence["sha256"])
        # A data record cannot authenticate itself by supplying a verification label.
        if data.get("verified_convergence", "unverified") not in ("unverified", "unknown"):
            raise ContractError(RejectReason.CONVERGENCE)
    elif data.get("verified_convergence", "unknown") not in ("unverified", "unknown"):
        raise ContractError(RejectReason.CONVERGENCE)
    for path_key in ("source_path", "reference_path", "checkpoint_path"):
        if path_key in data:
            portable_manifest_path(data[path_key])
    copied = deepcopy(data)
    return Phase51Record(1, data["scoped_id"], data["cohort"], data["role"],
                         mechanism, k, data["sample"], _digest(data["source_sha256"]),
                         float(energy), _freeze(counts), float(nominal), float(actual),
                         data["reference_id"], _digest(data["reference_sha256"]),
                         _freeze({key: float(v) for key, v in refs.items()}),
                         _digest(data["checkpoint_sha256"]), data["protocol_id"],
                         execution, convergence, _freeze(copied))


def validate_cohort(records: list[Phase51Record]) -> None:
    if not records:
        raise ContractError(RejectReason.MISSING)
    seen: dict[str, Phase51Record] = {}
    logical_seen: set[tuple[str, str, int, int]] = set()
    for record in records:
        if not record.analysis_eligible:
            raise ContractError(RejectReason.IDENTITY)
        logical = (record.cohort, record.mechanism, record.k, record.sample)
        if logical in logical_seen:
            raise ContractError(RejectReason.IDENTITY)
        logical_seen.add(logical)
        previous = seen.get(record.scoped_id)
        if previous is not None:
            if previous != record:
                raise ContractError(RejectReason.IDENTITY)
            raise ContractError(RejectReason.IDENTITY)
        seen[record.scoped_id] = record
        if record.reference_id != records[0].reference_id or record.reference_sha256 != records[0].reference_sha256:
            raise ContractError(RejectReason.REFERENCE)
        if record.reference_energies_eV_per_fu != records[0].reference_energies_eV_per_fu:
            raise ContractError(RejectReason.REFERENCE)
        if record.cohort != records[0].cohort:
            raise ContractError(RejectReason.IDENTITY)
        if (record.checkpoint_sha256, record.protocol_id, record.role) != (
            records[0].checkpoint_sha256, records[0].protocol_id, records[0].role
        ):
            raise ContractError(RejectReason.IDENTITY)


def portable_manifest_path(value: str) -> str:
    """Return a normalized relative POSIX path; reject traversal and absolutes."""
    if type(value) is not str or not value or "\\" in value or ":" in value or value.startswith("/"):
        raise ContractError(RejectReason.PATH)
    parts = value.split("/")
    for part in parts:
        stem = part.split(".", 1)[0].upper()
        if (part in ("", ".", "..") or part.endswith(".") or
            not re.fullmatch(r"[A-Za-z0-9_.-]+", part) or
            stem in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}):
            raise ContractError(RejectReason.PATH)
    return "/".join(parts)


def canonical_digest(record: Phase51Record) -> str:
    raw = json.dumps(record.to_dict(), sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()
