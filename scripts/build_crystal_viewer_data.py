"""Build the bounded offline crystal viewer payload from verified geometry.

Use the same local ASE, NumPy and Matplotlib environment as the crystal renderer.
The three CIF inputs and the accepted six-structure subset are read only.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path

from ase import Atoms
from ase.build import make_supercell

from render_showcase_crystals import (
    BASIS, EXPECTED_SHA256, SUPERCELL, repeat_face_segments, verify_and_read,
)


ROOT = Path(__file__).resolve().parents[1]
RELAXED = ROOT / "examples/interactive/k4_relaxed_structures.chemiscope.json.gz"
RELAXED_SHA256 = "90370c416d9a2b4afddc7c2bf4c4279accc871441fa2dac3ada233d0be791898"
INITIAL_IDS = {
    "vn": "July_2025_no_seed_batch_3/GaN_MgSub12_VN4_Sample1000_20250725_163201",
    "mgi": "July_2025_no_seed_batch_3/GaN_MgSub8_MgInt4_Sample1000_20250726_201742",
}


def view(key, atoms, role, source, sha256, *, repeat=False, cohort=None,
         mechanism=None, energy_role=None, energy=None):
    return {
        "key": key,
        "role": role,
        "source": source,
        "sha256": sha256,
        "repeat": repeat,
        "cohort": cohort,
        "mechanism": mechanism,
        "energyRole": energy_role,
        "energy": energy,
        "cell": atoms.cell.tolist(),
        "cellParameters": atoms.cell.cellpar().tolist(),
        "atoms": [
            [symbol, *position]
            for symbol, position in zip(atoms.get_chemical_symbols(), atoms.positions.tolist())
        ],
    }


def payload(parent_cif: Path, vn_cif: Path, mgi_cif: Path, relaxed: Path) -> dict:
    parent = verify_and_read("parent", parent_cif)
    orthorhombic = make_supercell(parent, BASIS, wrap=True)
    supercell = make_supercell(orthorhombic, SUPERCELL, wrap=True)
    parent_source = "GaN_MaterialsProject.cif"
    parent_hash = EXPECTED_SHA256["parent"].lower()
    views = [
        view("hexagonal", parent, "parent", parent_source, parent_hash),
        view("orthorhombic", orthorhombic, "parent", parent_source, parent_hash),
        view("supercell", supercell, "parent", parent_source, parent_hash, repeat=True),
    ]
    for mechanism, path in (("vn", vn_cif), ("mgi", mgi_cif)):
        atoms = verify_and_read(mechanism, path)
        views.append(view(f"initial-{mechanism}", atoms, "initial", INITIAL_IDS[mechanism],
                          EXPECTED_SHA256[mechanism].lower(), repeat=True, cohort="July3",
                          mechanism=mechanism))

    if hashlib.sha256(relaxed.read_bytes()).hexdigest() != RELAXED_SHA256:
        raise ValueError("Accepted Chemiscope dataset SHA-256 mismatch")
    with gzip.open(relaxed, "rt", encoding="utf-8") as handle:
        data = json.load(handle)
    properties = {name: prop["values"] for name, prop in data["properties"].items()}
    for index, structure in enumerate(data["structures"]):
        cohort = properties["Cohort"][index]
        mechanism = properties["Mechanism"][index].lower()
        cell = [structure["cell"][offset:offset + 3] for offset in range(0, 9, 3)]
        atoms = Atoms(structure["names"], positions=list(zip(*(structure[axis] for axis in "xyz"))),
                      cell=cell, pbc=True)
        views.append(view(f"{cohort.lower()}-{mechanism}", atoms, "relaxed",
                          properties["Structure ID"][index], properties["Relaxed CIF SHA-256"][index],
                          repeat=True, cohort=cohort, mechanism=mechanism,
                          energy_role=properties["Energy role"][index],
                          energy=properties["Total energy"][index]))

    return {"schema": 1, "repeatFaceSegments": repeat_face_segments(), "views": views}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent-cif", required=True, type=Path)
    parser.add_argument("--vn-cif", required=True, type=Path)
    parser.add_argument("--mgi-cif", required=True, type=Path)
    parser.add_argument("--relaxed", default=RELAXED, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    data = payload(args.parent_cif, args.vn_cif, args.mgi_cif, args.relaxed)
    args.output.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n",
                           encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
