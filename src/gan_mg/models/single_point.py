"""Dependency-free boundary for one raw, fixed-geometry evaluation.

The evaluator is injected by the caller. This module deliberately does not parse
structures, import ASE/Torch/MACE, load checkpoints, or make admission decisions.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from typing import Any, Mapping, Protocol, Sequence


def _finite_number(value: Any) -> bool:
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def _matrix(value: Sequence[Sequence[Any]], rows: int, cols: int, name: str) -> tuple[tuple[float, ...], ...]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence) or len(value) != rows:
        raise ValueError(f"{name} must have shape ({rows}, {cols})")
    result = []
    for row in value:
        if isinstance(row, (str, bytes)) or not isinstance(row, Sequence) or len(row) != cols or not all(_finite_number(v) for v in row):
            raise ValueError(f"{name} must have shape ({rows}, {cols}) with finite numbers")
        result.append(tuple(float(v) for v in row))
    return tuple(result)


@dataclass(frozen=True)
class AtomicGeometry:
    """Immutable geometry snapshot; species and atom order are significant."""

    species: tuple[str, ...]
    positions_angstrom: tuple[tuple[float, float, float], ...]
    cell_angstrom: tuple[tuple[float, float, float], ...]
    pbc: tuple[bool, bool, bool]

    def __post_init__(self) -> None:
        """Validate every construction path and detach mutable caller buffers."""
        species = self.species
        if (isinstance(species, (str, bytes)) or not isinstance(species, Sequence) or
                not species or any(type(symbol) is not str or not symbol for symbol in species)):
            raise ValueError("species must be a nonempty ordered sequence of nonempty strings")
        positions = self.positions_angstrom
        if isinstance(positions, (str, bytes)) or not isinstance(positions, Sequence) or len(positions) != len(species):
            raise ValueError("positions must contain one row per atom")
        pbc = self.pbc
        if isinstance(pbc, (str, bytes)) or not isinstance(pbc, Sequence) or len(pbc) != 3 or any(type(v) is not bool for v in pbc):
            raise ValueError("pbc must contain three booleans")
        object.__setattr__(self, "species", tuple(species))
        object.__setattr__(self, "positions_angstrom", _matrix(positions, len(species), 3, "positions"))
        object.__setattr__(self, "cell_angstrom", _matrix(self.cell_angstrom, 3, 3, "cell"))
        object.__setattr__(self, "pbc", tuple(pbc))

    @classmethod
    def from_values(
        cls,
        species: Sequence[str],
        positions_angstrom: Sequence[Sequence[float]],
        cell_angstrom: Sequence[Sequence[float]],
        pbc: Sequence[bool],
    ) -> "AtomicGeometry":
        return cls(species, positions_angstrom, cell_angstrom, pbc)

    def canonical_bytes(self) -> bytes:
        payload = {"species": list(self.species), "positions_angstrom": self.positions_angstrom,
                   "cell_angstrom": self.cell_angstrom, "pbc": self.pbc}
        return json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.canonical_bytes()).hexdigest()


class RawEvaluator(Protocol):
    def __call__(self, geometry: Mapping[str, Any]) -> Mapping[str, Any]: ...


@dataclass(frozen=True)
class SinglePointResult:
    geometry_sha256: str
    declared_checkpoint_sha256: str
    declared_protocol_sha256: str
    energy_eV_cell: float
    forces_eV_per_angstrom: tuple[tuple[float, float, float], ...]
    stress_eV_per_angstrom3: tuple[tuple[float, float, float], ...]
    runtime_evidence: tuple[tuple[str, str], ...] | None = None
    runtime_evidence_sha256: str | None = None
    force_convention: str = "negative_energy_gradient"
    stress_convention: str = "tensile_positive"
    execution_complete: bool = True
    convergence: str = "unassessed"
    scientific_eligible: bool = False

    @property
    def checkpoint_sha256(self) -> str:
        """Compatibility alias; this digest is declared by the caller, not verified here."""
        return self.declared_checkpoint_sha256

    @property
    def protocol_sha256(self) -> str:
        """Compatibility alias; this digest covers declared protocol metadata only."""
        return self.declared_protocol_sha256


class SinglePointAdapter:
    """Validate and bind injected evaluator outputs to frozen inputs/provenance."""

    def __init__(self, evaluator: RawEvaluator, checkpoint_sha256: str, protocol: Mapping[str, Any]):
        if not callable(evaluator):
            raise TypeError("evaluator must be callable")
        self._evaluator = evaluator
        if type(checkpoint_sha256) is not str or len(checkpoint_sha256) != 64 or any(
            c not in "0123456789abcdef" for c in checkpoint_sha256
        ):
            raise ValueError("checkpoint_sha256 must be a lowercase SHA-256 digest")
        self._checkpoint_sha256 = checkpoint_sha256
        if type(protocol) is not dict:
            raise TypeError("protocol must be a JSON object")
        if (type(protocol.get("device")) is not str or protocol["device"] != "cpu" or
                type(protocol.get("dtype")) is not str or protocol["dtype"] != "float64" or
                type(protocol.get("batch")) is not int or protocol["batch"] != 1):
            raise ValueError("protocol must explicitly declare device='cpu', dtype='float64', and integer batch=1")
        protocol_bytes = json.dumps(protocol, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
        self._protocol_sha256 = hashlib.sha256(protocol_bytes).hexdigest()

    def evaluate(self, geometry: AtomicGeometry) -> SinglePointResult:
        if not isinstance(geometry, AtomicGeometry):
            raise TypeError("geometry must be an AtomicGeometry snapshot")
        frozen_digest = geometry.sha256
        # The evaluator receives detached mutable buffers, never the caller's geometry.
        request = {"species": list(geometry.species),
                   "positions_angstrom": [list(row) for row in geometry.positions_angstrom],
                   "cell_angstrom": [list(row) for row in geometry.cell_angstrom],
                   "pbc": list(geometry.pbc)}
        before = json.dumps(request, sort_keys=True, separators=(",", ":"), allow_nan=False)
        raw = self._evaluator(request)
        after = json.dumps(request, sort_keys=True, separators=(",", ":"), allow_nan=False)
        if after != before or geometry.sha256 != frozen_digest:
            raise ValueError("evaluator mutated the input geometry")
        required = {"energy_eV_cell", "forces_eV_per_angstrom", "stress_eV_per_angstrom3"}
        if not isinstance(raw, Mapping) or set(raw) != required:
            raise ValueError("evaluator result must contain exactly the required raw energy, forces, and stress fields")
        energy = raw["energy_eV_cell"]
        if not _finite_number(energy):
            raise ValueError("energy_eV_cell must be finite")
        forces = _matrix(raw["forces_eV_per_angstrom"], len(geometry.species), 3, "forces")
        stress = _matrix(raw["stress_eV_per_angstrom3"], 3, 3, "stress")
        return SinglePointResult(frozen_digest, self._checkpoint_sha256, self._protocol_sha256,
                                 float(energy), forces, stress)
