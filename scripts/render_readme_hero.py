"""Render the README cover from the public crystal viewer payload.

Run from the repository root: python scripts/render_readme_hero.py
"""

import hashlib
import json
import math

from render_readme_visuals import OUTPUT, SOURCE, SOURCE_SHA256, svg


PALETTE = {"Ga": ("#cabba5", 10), "N": ("#82a7ad", 8), "Mg": ("#d4946e", 13)}
AZIMUTH, ELEVATION = map(math.radians, (22, 12))
WIDTH, HEIGHT = 840, 300
SCALE = 66  # SVG units per angstrom
HALF_DEPTH = 3.75  # angstroms on either side of the selected Mg


def project(position, center):
    x, y, z = (p - c for p, c in zip(position, center))
    forward = math.cos(AZIMUTH) * x + math.sin(AZIMUTH) * y
    across = -math.sin(AZIMUTH) * x + math.cos(AZIMUTH) * y
    up = math.cos(ELEVATION) * z - math.sin(ELEVATION) * forward
    depth = math.cos(ELEVATION) * forward + math.sin(ELEVATION) * z
    return 540 + SCALE * across, HEIGHT / 2 - SCALE * up, depth


def hero():
    payload = SOURCE.read_bytes()
    if hashlib.sha256(payload).hexdigest() != SOURCE_SHA256:
        raise ValueError("Public crystal viewer payload SHA-256 mismatch")
    view = next(view for view in json.loads(payload)["views"] if view["key"] == "july2-mgi")
    cell_center = [sum(column) / 2 for column in zip(*view["cell"])]
    center = min((atom[1:] for atom in view["atoms"] if atom[0] == "Mg"),
                 key=lambda position: math.dist(position, cell_center))
    atoms = sorted(
        ((project(position, center), species) for species, *position in view["atoms"]),
        key=lambda atom: atom[0][2],
    )
    elements = [
        f'<!-- Public view {view["key"]}, CIF {view["source"]}, SHA-256 {view["sha256"]} -->',
        f'<defs><clipPath id="crop"><rect width="{WIDTH}" height="{HEIGHT}"/></clipPath></defs>',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#192d32"/>',
        '<g clip-path="url(#crop)">',
    ]
    for (x, y, depth), species in atoms:
        color, radius = PALETTE[species]
        if abs(depth) <= HALF_DEPTH and -radius < x < WIDTH + radius and -radius < y < HEIGHT + radius:
            opacity = 0.37 + 0.63 * (depth + HALF_DEPTH) / (2 * HALF_DEPTH)
            elements.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius}" fill="{color}" fill-opacity="{opacity:.2f}"/>')
    elements.append("</g>")
    return svg(
        HEIGHT, "Detail of a relaxed Mg-doped GaN structure",
        "Orthographic crop of archived Batch 2 Mg-interstitial sample 1. "
        "Ga is sand, N is blue-green and Mg is copper. Circles show atom centers without bonds.",
        elements,
    )


if __name__ == "__main__":
    (OUTPUT / "readme_editorial_hero.svg").write_text(hero(), encoding="utf-8", newline="\n")
