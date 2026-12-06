from __future__ import annotations

from dataclasses import dataclass
import math
import hashlib
import json
import platform
import sys
from dataclasses import replace
from typing import Any, Callable, Sequence

from gan_mg.models.base import EnergyModel, StructureConfig
from gan_mg.models.single_point import AtomicGeometry, RawEvaluator, SinglePointAdapter, SinglePointResult


@dataclass(frozen=True)
class MACEBackend(EnergyModel):
    """Optional fixed-geometry MACE bridge; loading remains an external gated step."""

    dependency_hint: str = "ASE and MACE 0.3.10 in the approved CPU environment"

    _ATOMIC_NUMBERS = {"N": 7, "Mg": 12, "Ga": 31}
    _CELL_RCOND_MIN = 1.0e-10

    @classmethod
    def validate_geometry(cls, geometry: AtomicGeometry, supported_atomic_numbers: set[int]) -> None:
        """Require the exact ordered Ga/Mg/N periodic cell this smoke supports.

        Conditioning is the scale-relative reciprocal infinity-norm condition
        estimate ||A||inf * ||A^-1||inf, computed on the full cell matrix.
        Its reciprocal must exceed the frozen 1e-10 floor.
        """
        if not isinstance(geometry, AtomicGeometry):
            raise TypeError("geometry must be an AtomicGeometry snapshot")
        if geometry.pbc != (True, True, True):
            raise ValueError("MACE single-point geometry must be periodic in all three directions")
        unknown = [symbol for symbol in geometry.species if symbol not in cls._ATOMIC_NUMBERS]
        if unknown:
            raise ValueError(f"unsupported smoke species: {unknown!r}")
        unsupported = [symbol for symbol in geometry.species
                       if cls._ATOMIC_NUMBERS[symbol] not in supported_atomic_numbers]
        if unsupported:
            raise ValueError(f"species are absent from the pinned model table: {unsupported!r}")
        a, b, c = geometry.cell_angstrom
        determinant = (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            - a[1] * (b[0] * c[2] - b[2] * c[0])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        )
        if not math.isfinite(determinant) or determinant <= 0.0:
            raise ValueError("cell must have finite positive right-handed volume")
        inv = (
            ((b[1]*c[2]-b[2]*c[1])/determinant, (a[2]*c[1]-a[1]*c[2])/determinant, (a[1]*b[2]-a[2]*b[1])/determinant),
            ((b[2]*c[0]-b[0]*c[2])/determinant, (a[0]*c[2]-a[2]*c[0])/determinant, (a[2]*b[0]-a[0]*b[2])/determinant),
            ((b[0]*c[1]-b[1]*c[0])/determinant, (a[1]*c[0]-a[0]*c[1])/determinant, (a[0]*b[1]-a[1]*b[0])/determinant),
        )
        norm_a = max(sum(abs(v) for v in row) for row in (a,b,c))
        norm_inv = max(sum(abs(v) for v in row) for row in inv)
        rcond = 1.0 / (norm_a * norm_inv) if norm_a and norm_inv else 0.0
        if not math.isfinite(rcond) or rcond <= cls._CELL_RCOND_MIN:
            raise ValueError("cell is numerically singular or ill-conditioned (reciprocal full-cell condition <= 1e-10)")

    @classmethod
    def supported_atomic_numbers(cls, calculator: object) -> set[int]:
        """Read the loaded model's species table without importing Torch or MACE."""
        models = getattr(calculator, "models", None)
        if not isinstance(models, (list, tuple)) or len(models) != 1:
            raise ValueError("calculator must contain exactly one preloaded model")
        table = getattr(models[0], "atomic_numbers", None)
        if table is None:
            raise ValueError("preloaded model does not expose its atomic_numbers species table")
        values = table.tolist() if callable(getattr(table, "tolist", None)) else list(table)
        if not values or any(type(value) is not int for value in values):
            raise ValueError("model atomic_numbers table must contain integer atomic numbers")
        return set(values)

    @classmethod
    def _validate_calculator(cls, calculator: object, geometry: AtomicGeometry,
                             protocol: dict[str, object]) -> set[int]:
        if (type(protocol.get("device")) is not str or protocol["device"] != "cpu" or
                type(protocol.get("dtype")) is not str or protocol["dtype"] != "float64" or
                type(protocol.get("batch")) is not int or protocol["batch"] != 1):
            raise ValueError("MACE calculator protocol must explicitly declare CPU, float64, and batch=1")
        device = getattr(calculator, "device", None)
        device_type = getattr(device, "type", str(device))
        if device_type != "cpu":
            raise ValueError("preloaded calculator must be on CPU")
        models = getattr(calculator, "models", None)
        if not isinstance(models, (list, tuple)) or len(models) != 1:
            raise ValueError("calculator must contain exactly one preloaded model")
        model = models[0]
        floating_tensors = []
        for accessor_name in ("parameters", "buffers"):
            accessor = getattr(model, accessor_name, None)
            if not callable(accessor):
                raise ValueError(f"preloaded model does not expose {accessor_name} for dtype/device attestation")
            for tensor in accessor():
                dtype = str(getattr(tensor, "dtype", ""))
                if dtype in {"torch.int32", "torch.int64", "torch.long", "int32", "int64"}:
                    continue
                if dtype not in {"torch.float16", "torch.bfloat16", "torch.float32", "torch.float64", "float16", "bfloat16", "float32", "float64"}:
                    raise ValueError(f"preloaded model contains unsupported tensor dtype {dtype!r}")
                floating_tensors.append(tensor)
                if getattr(getattr(tensor, "device", None), "type", None) != "cpu" or dtype not in {"torch.float64", "float64"}:
                    raise ValueError("all floating model parameters and buffers must be CPU float64")
        if not floating_tensors:
            raise ValueError("preloaded model has no floating parameters or buffers to attest")
        supported = cls.supported_atomic_numbers(calculator)
        cls.validate_geometry(geometry, supported)
        return supported

    @staticmethod
    def stress_voigt_to_full(stress: Sequence[float]) -> tuple[tuple[float, float, float], ...]:
        """Expand ASE/MACE Voigt order (xx, yy, zz, yz, xz, xy) symmetrically."""
        values = stress.tolist() if callable(getattr(stress, "tolist", None)) else list(stress)
        if len(values) != 6 or any(type(value) not in (int, float) or not math.isfinite(value) for value in values):
            raise ValueError("ASE stress must be six finite Voigt components")
        xx, yy, zz, yz, xz, xy = (float(value) for value in values)
        return ((xx, xy, xz), (xy, yy, yz), (xz, yz, zz))

    def evaluate_calculator(
        self,
        geometry: AtomicGeometry,
        calculator: object,
        checkpoint_sha256: str,
        protocol: dict[str, object],
        *,
        atoms_factory: Callable[..., Any] | None = None,
    ) -> SinglePointResult:
        """Evaluate one fixed geometry with an already loaded, reviewed calculator.

        This method deliberately never constructs a MACE calculator or loads a
        checkpoint. The caller must obtain ``calculator`` through a separately
        reviewed restricted loader. ASE is imported only when this method runs.
        """
        self._validate_calculator(calculator, geometry, protocol)
        if atoms_factory is None:
            try:
                from ase import Atoms
            except ImportError as exc:
                raise RuntimeError("ASE is required for the optional MACE calculator") from exc
            atoms_factory = Atoms

        runtime_records: list[tuple[str, str]] = []
        model = calculator.models[0]
        floating_count = sum(
            1 for accessor_name in ("parameters", "buffers")
            for tensor in getattr(model, accessor_name)()
            if str(getattr(tensor, "dtype", "")) in {
                "torch.float16", "torch.bfloat16", "torch.float32", "torch.float64",
                "float16", "bfloat16", "float32", "float64",
            }
        )
        hook_api = getattr(model, "register_forward_hook", None)
        if not callable(hook_api):
            raise ValueError("preloaded model lacks a forward hook for runtime tensor attestation")
        forward_observations = 0

        def attest_named_float(mapping: object, names: tuple[str, ...], label: str) -> None:
            if not isinstance(mapping, dict):
                raise ValueError(f"actual {label} must be the named MACE tensor mapping")
            for name in names:
                tensor = mapping.get(name)
                if tensor is None or not hasattr(tensor, "dtype") or not hasattr(tensor, "device"):
                    raise ValueError(f"actual {label} lacks named tensor {name!r}")
                dtype = str(tensor.dtype)
                device = getattr(tensor.device, "type", str(tensor.device))
                if device != "cpu" or dtype != "torch.float64":
                    raise ValueError(f"actual {label} tensor {name!r} must be CPU FP64")
                runtime_records.append((f"{label}.{name}", f"{device}:{dtype}"))

        def attest_graph_indices(inputs: object) -> None:
            # MACE's forward uses these as graph/index fields; integer dtypes are
            # valid here and are deliberately excluded from the FP64 requirement.
            if not isinstance(inputs, dict):
                raise ValueError("actual model_inputs must be the named MACE input mapping")
            for name in ("edge_index", "batch", "ptr", "head"):
                tensor = inputs.get(name)
                if tensor is None:
                    if name == "head":  # optional in MACE forward
                        continue
                    raise ValueError(f"actual model_inputs lacks named graph index {name!r}")
                if not hasattr(tensor, "dtype") or not hasattr(tensor, "device"):
                    raise ValueError(f"actual graph index {name!r} is not a tensor")
                dtype = str(tensor.dtype)
                device = getattr(tensor.device, "type", str(tensor.device))
                if device != "cpu" or dtype not in {"torch.int32", "torch.int64", "torch.long"}:
                    raise ValueError(f"actual graph index {name!r} must be a CPU integer tensor")
                runtime_records.append((f"graph_index.{name}", f"{device}:{dtype}"))

        def forward_hook(_module: object, inputs: object, output: object) -> None:
            nonlocal forward_observations
            if not isinstance(inputs, (tuple, list)) or len(inputs) != 1:
                raise ValueError("actual MACE forward inputs must contain one named data mapping")
            data = inputs[0]
            attest_named_float(data, ("positions", "node_attrs", "cell", "shifts", "unit_shifts"), "model_inputs")
            attest_graph_indices(data)
            attest_named_float(output, ("energy", "forces", "stress"), "raw_model_outputs")
            forward_observations += 1

        handle = hook_api(forward_hook)

        def evaluate(request: dict[str, object]) -> dict[str, object]:
            atoms = atoms_factory(
                symbols=request["species"],
                positions=request["positions_angstrom"],
                cell=request["cell_angstrom"],
                pbc=request["pbc"],
            )
            atoms.calc = calculator
            force_values = atoms.get_forces()
            if callable(getattr(force_values, "tolist", None)):
                force_values = force_values.tolist()
            return {
                "energy_eV_cell": atoms.get_potential_energy(),
                "forces_eV_per_angstrom": force_values,
                "stress_eV_per_angstrom3": self.stress_voigt_to_full(atoms.get_stress(voigt=True)),
            }

        try:
            result = SinglePointAdapter(evaluate, checkpoint_sha256, protocol).evaluate(geometry)
        finally:
            handle.remove()
        if forward_observations == 0:
            raise ValueError("MACE calculator returned results without an observed model forward")
        code_sha = hashlib.sha256(open(__file__, "rb").read()).hexdigest()
        runtime_records.extend((("runtime_device", str(getattr(getattr(calculator, "device", None), "type", getattr(calculator, "device", None)))),
                                ("python", sys.version.split()[0]),
                                ("platform", platform.platform()),
                                ("evaluator_code_sha256", code_sha),
                                ("model_type", f"{type(model).__module__}.{type(model).__qualname__}"),
                                ("parameters_buffers", f"{floating_count} floating CPU FP64 tensors")))
        records = tuple(runtime_records)
        evidence_hash = hashlib.sha256(json.dumps(records, separators=(",", ":")).encode()).hexdigest()
        return replace(result, runtime_evidence=records, runtime_evidence_sha256=evidence_hash)

    def evaluate_single_point(
        self,
        geometry: AtomicGeometry,
        evaluator: RawEvaluator,
        checkpoint_sha256: str,
        protocol: dict[str, object],
    ) -> SinglePointResult:
        """Adapt one caller-provided calculator result under strict raw-output checks.

        Real checkpoint loading remains outside this adapter until provenance,
        usage rights, and a vetted deserialization policy are separately cleared.
        """
        return SinglePointAdapter(evaluator, checkpoint_sha256, protocol).evaluate(geometry)

    def evaluate(self, configs: Sequence[StructureConfig]) -> list[float]:
        raise NotImplementedError(
            "The 'mace' backend is a placeholder and is not wired into this local demo "
            f"workflow yet. Install and configure {self.dependency_hint} on HPC, then "
            "import generated energies with `ganmg import`."
        )
