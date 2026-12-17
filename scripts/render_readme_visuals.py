"""Regenerate both README SVGs with Python 3.10+ and the public viewer payload.

Run from the repository root: python scripts/render_readme_visuals.py
"""

import hashlib
import json
import math
from collections import Counter
from itertools import product
from pathlib import Path
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "research/crystal-views.json"
SOURCE_SHA256 = "c66ef456890d7fcf8fd02c8bf7411089a66a35b06e2212a8a1f69d757fb935ff"
OUTPUT = ROOT / "examples/showcase_visuals"

INK, TEAL, WASH, PAPER, LINE = "#152d35", "#0a5a57", "#f0f6f5", "#fcfdfc", "#d2e0df"
ELEMENTS = {
    "Ga": ("#a89070", "#d3c2aa", "#7c6953", 3.9),
    "N": ("#4f83a9", "#93b8d1", "#366486", 3.2),
    "Mg": ("#df6b31", "#ffac75", "#9f461f", 5.8),
}
AZIMUTH, ELEVATION = map(math.radians, (-54, 26))
PIXELS_PER_ANGSTROM = 12
HEADLINE = "Exploring defect compensation through machine learning"
SUBTITLE = "An atomistic study of competing defect mechanisms in Mg-doped GaN."


def label(x, y, size, value, *, serif=False, color=INK, bold=False, center=False):
    family = "Georgia, Times New Roman, serif" if serif else "Segoe UI, Arial, sans-serif"
    weight = ' font-weight="600"' if bold else ""
    anchor = ' text-anchor="middle"' if center else ""
    return (f'<text x="{x}" y="{y}" fill="{color}" font-family="{family}" '
            f'font-size="{size}"{weight}{anchor}>{value}</text>')


def sub(symbol):
    return f'<tspan baseline-shift="sub" font-size="72%">{symbol}</tspan>'


def rule(x1, y1, x2, y2):
    return f'<path d="M{x1} {y1}H{x2}" stroke="{LINE}" />' if y1 == y2 else (
        f'<path d="M{x1} {y1}V{y2}" stroke="{LINE}" />'
    )


def panel(x, y, width, height, fill):
    return (f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
            f'rx="12" fill="{fill}" stroke="{LINE}" />')


def svg(height, title, description, elements):
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="840" height="{height}" '
        f'viewBox="0 0 840 {height}" role="img" aria-labelledby="title description">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="description">{escape(description)}</desc>',
        *elements,
        '</svg>',
        '',
    ])


def banner():
    return svg(
        473, HEADLINE,
        SUBTITLE + " The nitrogen-vacancy recipe pairs a nitrogen vacancy with three Mg atoms on Ga sites. "
        "The interstitial recipe pairs interstitial Mg with two Mg atoms on Ga sites. "
        "The recipes are construction bookkeeping only. "
        "Pretrained MACE estimates energies and forces in the original modelling. "
        "The downstream comparison starts from supplied energies.",
        [
            panel(0.5, 0.5, 839, 472, WASH),
            '<rect x="1" y="1" width="838" height="244" rx="11" fill="' + PAPER + '"/>',
            f'<path d="M48 35h58" stroke="{TEAL}" stroke-width="3" />',
            label(48, 95, 54, "Exploring defect compensation", serif=True),
            label(48, 152, 54, "through machine learning", serif=True),
            label(48, 196, 28, "An atomistic study of competing defect"),
            label(48, 229, 28, "mechanisms in Mg-doped GaN."),
            rule(1, 252, 839, 252),
            label(48, 285, 24, "Defect recipes · construction bookkeeping only", color=TEAL, bold=True),
            label(48, 320, 26, "Nitrogen vacancy"),
            label(447, 320, 26, "Mg interstitial"),
            label(48, 364, 40, f"V{sub('N')} + 3 Mg{sub('Ga')}", serif=True),
            label(447, 364, 40, f"Mg{sub('i')} + 2 Mg{sub('Ga')}", serif=True),
            rule(420, 302, 420, 371),
            rule(48, 386, 792, 386),
            label(48, 415, 21, "ORIGINAL MODELLING", color=TEAL, bold=True),
            label(447, 415, 21, "DOWNSTREAM ANALYSIS", color=TEAL, bold=True),
            label(48, 444, 23, "Pretrained MACE energies &amp; forces"),
            label(447, 444, 23, "Starts from supplied energies"),
        ],
    )


def project(point, center, panel_x):
    """Orthographic camera with z up. Increasing depth points toward the viewer."""
    x, y, z = (p - c for p, c in zip(point, center))
    horizontal = -math.sin(AZIMUTH) * x + math.cos(AZIMUTH) * y
    forward = math.cos(AZIMUTH) * x + math.sin(AZIMUTH) * y
    vertical = math.cos(ELEVATION) * z - math.sin(ELEVATION) * forward
    depth = math.cos(ELEVATION) * forward + math.sin(ELEVATION) * z
    return panel_x + horizontal * PIXELS_PER_ANGSTROM, 297 - vertical * PIXELS_PER_ANGSTROM, depth


def draw_structure(view, panel_x):
    cell = view["cell"]
    if any(cell[i][j] != 0 for i in range(3) for j in range(3) if i != j):
        raise ValueError("Expected archived orthorhombic CIF axes along x, y and z")
    lengths = tuple(cell[i][i] for i in range(3))
    center = tuple(length / 2 for length in lengths)
    corners = {
        corner: project([bit * length for bit, length in zip(corner, lengths)], center, panel_x)
        for corner in product((0, 1), repeat=3)
    }
    back, front = [], []
    near_corner = max(corners, key=lambda corner: corners[corner][2])
    for corner, (x1, y1, _) in corners.items():
        for axis, bit in enumerate(corner):
            if bit:
                continue
            other = (*corner[:axis], 1, *corner[axis + 1:])
            x2, y2, _ = corners[other]
            hidden = not any(corner[i] == near_corner[i] for i in range(3) if i != axis)
            edge = f'M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}'
            (back if hidden else front).append(edge)

    atoms = sorted(
        ((project(position, center, panel_x), species) for species, *position in view["atoms"]),
        key=lambda atom: atom[0][2],
    )
    return [
        f'<path d="{" ".join(back)}" fill="none" stroke="#9db1b2" stroke-width="1.4" '
        'stroke-dasharray="4 3"/>',
        *[
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{ELEMENTS[species][3]}" fill="url(#{species})"/>'
            for (x, y, _), species in atoms
        ],
        f'<path d="{" ".join(front)}" fill="none" stroke="#526c72" stroke-width="1.55"/>',
    ]


def comparison():
    payload = SOURCE.read_bytes()
    if hashlib.sha256(payload).hexdigest() != SOURCE_SHA256:
        raise ValueError("Public crystal viewer payload SHA-256 mismatch")
    views = {v["key"]: v for v in json.loads(payload)["views"]}
    definitions = ["<defs>"]
    for species, (base, highlight, shadow, _) in ELEMENTS.items():
        definitions.extend([
            f'<radialGradient id="{species}" cx="35%" cy="30%" r="72%">',
            f'<stop offset="0" stop-color="{highlight}"/>',
            f'<stop offset=".63" stop-color="{base}"/>',
            f'<stop offset="1" stop-color="{shadow}"/>',
            '</radialGradient>',
        ])
    definitions.append("</defs>")
    items = [
        *definitions,
        f'<!-- Coordinate source research/crystal-views.json, SHA-256 {SOURCE_SHA256} -->',
        panel(0.5, 0.5, 839, 513, PAPER),
        label(420, 41, 24, "Batch 3 · initial geometries · k = 4", color=TEAL, bold=True, center=True),
    ]
    sources = []
    for key, panel_x, name, ga, n in (
        ("initial-vn", 215, "Nitrogen vacancy", 168, 176),
        ("initial-mgi", 625, "Mg interstitial", 172, 180),
    ):
        view = views[key]
        counts = Counter(atom[0] for atom in view["atoms"])
        if (view["role"], view["cohort"], counts) != ("initial", "July3", {"Ga": ga, "Mg": 12, "N": n}):
            raise ValueError(f"Unexpected metadata or composition for {key}")
        sources.append(f'{name}: Ga: {ga}, Mg: 12, N: {n}. Source: {view["source"]}.')
        items.extend([
            f'<!-- {view["source"]}, initial CIF SHA-256 {view["sha256"]} -->',
            panel(panel_x - 194, 61, 388, 389, WASH),
            label(panel_x, 98, 33, name, serif=True, center=True),
            label(panel_x, 131, 28, f"Ga{sub(ga)}Mg{sub(12)}N{sub(n)}", center=True),
            *draw_structure(view, panel_x),
        ])

    for x, (species, (base, _, _, _)) in zip((47, 151, 245), ELEMENTS.items()):
        items.append(f'<circle cx="{x}" cy="484" r="9" fill="{base}"/>')
        items.append(label(x + 17, 492, 24, species))
    scale_width = 5 * PIXELS_PER_ANGSTROM
    items.extend([
        f'<path d="M660 480v8m0-4h{scale_width}m0-4v8" fill="none" stroke="#526c72" stroke-width="2"/>',
        label(737, 492, 24, "5 Å"),
    ])
    return svg(
        514, "Archived Batch 3 initial structures at nominal k = 4",
        " ".join(sources) + " Shared orthographic camera and scale. The outlines show the "
        "CIF cell frames. Atom centers are shown without bonds. Ga is tan, N blue and Mg orange.",
        items,
    )


if __name__ == "__main__":
    figures = {
        "readme_compensation_banner.svg": banner(),
        "readme_initial_structures.svg": comparison(),
    }
    for filename, content in figures.items():
        (OUTPUT / filename).write_text(content, encoding="utf-8", newline="\n")
