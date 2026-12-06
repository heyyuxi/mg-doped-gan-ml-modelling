"""Draw the GaN graphical abstract as two self-contained, scalable SVGs.

Run: python scripts/render_mlip_workflow.py [--output-dir DIRECTORY]

Inputs are the accepted crystal-viewer payload and balanced-gap CSV. The
parent and local environment are orthographic projections of those records.
The force arrow is illustrative. The renderer never evaluates a model.
See docs/mlip-workflow-figure.md for source attribution and figure text.
"""

from __future__ import annotations

import argparse
import csv
from html import escape
from itertools import product
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "examples/showcase_visuals"
GAP_SOURCE = ROOT / "examples/research_results/source_balanced_gap_298K.csv"
GEOMETRY_SOURCE = ROOT / "research/crystal-views.json"
ENVIRONMENT_ID = "July_2025_no_seed_batch_3/GaN_MgSub12_VN4_Sample1_20250725_163152"
GEOMETRY_HASHES = {
    "supercell": "a9104e9148ff390e8069107631932f92e98da91d23c7d57253d652e59c5a196f",
    "july3-vn": "66d5ba9267ad967d74f6fd44eae57816e608b0f90c379d9ecb43698a33b175fa",
}
COHORTS = {"July1": "Batch 1", "July2": "Batch 2", "July3": "Batch 3", "pooled": "Pooled"}
PANEL_WIDTH, PANEL_HEIGHT = 350, 393
PAPER, INK, MUTED = "#f7f6f0", "#192c31", "#42565d"
TEAL, RULE = "#176454", "#d2dad5"
N, GA, MG = "#4c89b8", "#a38e6e", "#e87942"
ELEMENTS = {"Ga": GA, "N": N, "Mg": MG}
TITLE = "From Mg defects to balanced energies"


def label(x, y, value, size=16, *, weight=400, fill=INK, anchor="start", tracking=0):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" letter-spacing="{tracking}">'
            f'{escape(value)}</text>')


def rect(x, y, w, h, fill, radius=0, stroke="none"):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'rx="{radius}" fill="{fill}" stroke="{stroke}"/>')


def line(x1, y1, x2, y2, stroke, *, width=1, dash=None):
    pattern = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{stroke}" stroke-width="{width}" stroke-linecap="round"{pattern}/>')


def dot(x, y, radius, fill, *, stroke="none", width=1):
    return (f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')


def arrow(x1, y1, x2, y2, color=TEAL, *, width=1.7):
    angle = math.atan2(y2 - y1, x2 - x1)
    wings = [
        line(x2, y2, x2 - 6 * math.cos(angle + offset), y2 - 6 * math.sin(angle + offset),
             color, width=width)
        for offset in (-0.65, 0.65)
    ]
    return line(x1, y1, x2, y2, color, width=width) + "".join(wings)


def translated(x, y, content):
    return f'<g transform="translate({x} {y})">{content}</g>'


def atom(x, y, radius, species):
    return dot(x, y, radius, f"url(#atom-{species})", stroke="#faf9f5", width=0.45)


def unit(vector):
    norm = math.hypot(*vector)
    return [value / norm for value in vector]


def projector(x_axis, y_axis):
    """Return a rigid orthographic projection with a front-to-back sort axis."""
    u = unit(x_axis)
    component_along_u = math.fsum(a * b for a, b in zip(u, y_axis))
    v = unit([y - component_along_u * x for x, y in zip(u, y_axis)])
    depth = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]

    def project(position):
        return tuple(math.fsum(a * b for a, b in zip(axis, position)) for axis in (u, v, depth))

    return project


def cell_point(cell, coefficients):
    return [math.fsum(factor * vector[i] for factor, vector in zip(coefficients, cell)) for i in range(3)]


def parent_crystal(parent):
    project = projector((0.87, 0.20, 0), (0.17, -0.47, -0.90))
    cell = parent["cell"]
    corners = {key: project(cell_point(cell, key)) for key in product((0, 1), repeat=3)}
    axes = list(zip(*corners.values()))
    x_min, y_min, z_min = map(min, axes)
    x_max, y_max, z_max = map(max, axes)
    scale = min(216 / (x_max - x_min), 133 / (y_max - y_min))

    def xy(position):
        x, y, _ = position
        return 175 + (x - (x_min + x_max) / 2) * scale, 152 + (y - (y_min + y_max) / 2) * scale

    edges = [line(*xy(start), *xy(end), "#879a9b", width=1.05)
             for first, start in corners.items() for last, end in corners.items()
             if first < last and sum(a != b for a, b in zip(first, last)) == 1]
    atoms = [(project(position), species) for species, *position in parent["atoms"]]
    spheres = [atom(*xy(position), 1.85 + 1.15 * (z_max - position[2]) / (z_max - z_min), species)
               for position, species in sorted(atoms, key=lambda entry: -entry[0][2])]
    return "".join(edges + spheres)


def local_environment(view):
    """Select geometric neighbors of the first Mg in source order, with PBC."""
    center = next(position for species, *position in view["atoms"] if species == "Mg")
    shifts = [cell_point(view["cell"], key) for key in product((-1, 0, 1), repeat=3)]
    project = projector((-0.4695, -0.8829, 0), (-0.3731, 0.1984, 0.9063))
    neighbors = []
    for species, *position in view["atoms"]:
        for shift in shifts:
            delta = [coordinate + offset - origin for coordinate, offset, origin in zip(position, shift, center)]
            if 0.01 < math.hypot(*delta) <= 3.2:
                neighbors.append((project(delta), species))

    origin_x, origin_y = 71, 155

    def xy(point):
        return origin_x + 15.5 * point[0], origin_y + 15.5 * point[1]

    artwork = [f'<circle cx="{origin_x}" cy="{origin_y}" r="49" fill="#edf4f2" '
               'stroke="#76a393" stroke-dasharray="2 4"/>']
    artwork.extend(line(origin_x, origin_y, *xy(point), "#a3b8b5", dash="2 3") for point, _ in neighbors)
    artwork.extend(atom(*xy(point), {"Ga": 5.3, "N": 4.3, "Mg": 6}[species], species)
                   for point, species in sorted(neighbors, key=lambda entry: -entry[0][2]))
    artwork.append(atom(origin_x, origin_y, 11, "Mg"))
    return "".join(artwork)


def panel(kicker, title, *, analysis=False):
    paper = "#f2f8f4" if analysis else "#fffefa"
    return (rect(0.5, 0.5, PANEL_WIDTH - 1, PANEL_HEIGHT - 1, paper, 12, RULE)
            + label(18, 30, kicker, 14, fill=TEAL, weight=700, tracking=1.05)
            + label(18, 60, title, 23, weight=700))


def structure_panel(parent):
    parts = [panel("STRUCTURE DESIGN", "Build Mg configurations"),
             parent_crystal(parent), label(175, 240, "360-atom wurtzite GaN parent", 16, anchor="middle", weight=650),
             line(18, 254, 332, 254, RULE)]
    for x, species in ((26, "Ga"), (82, "N"), (129, "Mg")):
        parts.extend((atom(x, 274, 6.5, species), label(x + 12, 279, species, 15, fill=MUTED)))
    parts.extend((label(18, 309, "Nitrogen vacancy", 16, weight=700),
                  label(18, 330, "3 Mg replace Ga + 1 N site left empty", 16),
                  label(18, 358, "Mg interstitial", 16, weight=700),
                  label(18, 379, "2 Mg replace Ga + 1 Mg is inserted", 16)))
    return "".join(parts)


def model_panel(environment):
    parts = [panel("ENERGY EVALUATION", "Evaluate with MACE"),
             label(18, 86, "Atomic species and positions", 15, fill=MUTED),
             local_environment(environment),
             label(71, 223, "Local Mg", 15, anchor="middle", weight=650),
             label(71, 243, "environment", 15, anchor="middle", weight=650),
             arrow(124, 154, 148, 154),
             rect(154, 121, 177, 66, "#e6f1ec", 9),
             label(242.5, 148, "Pretrained MACE", 17, fill=TEAL, anchor="middle", weight=700),
             label(242.5, 169, "MACE-MPA-0 medium", 14, fill=MUTED, anchor="middle"),
             line(242.5, 187, 242.5, 198, TEAL), line(185, 198, 285, 198, TEAL),
             arrow(185, 198, 185, 211), arrow(285, 198, 285, 211),
             rect(138, 216, 94, 41, "#eff3f4", 6), rect(238, 216, 94, 41, "#eff3f4", 6),
             label(185, 233, "Total energy", 13.5, anchor="middle", weight=700),
             label(285, 233, "Atomic forces", 13.5, anchor="middle", weight=700),
             label(185, 249, "E", 13, anchor="middle", fill=MUTED),
             arrow(279.5, 250, 290.5, 241, MUTED, width=1.3),
             line(18, 269, 332, 269, RULE),
             label(18, 291, "Batch 2 and Batch 3", 16, weight=700),
             label(18, 313, "Single-point energies on archived", 16),
             label(18, 334, "relaxed geometries.", 16),
             label(18, 365, "Batch 1 energies are historical.", 16, fill=MUTED)]
    return "".join(parts)


def gap_chart(gaps):
    x0, x1, y0, y1 = 88, 320, 203, 315
    limits = (-40, 80)

    def x(value):
        return x0 + (value - limits[0]) / (limits[1] - limits[0]) * (x1 - x0)

    parts = [rect(round(x0, 2), y0, round(x(0) - x0, 2), y1 - y0, "#edf3f6"),
             rect(round(x(0), 2), y0, round(x1 - x(0), 2), y1 - y0, "#f7efe4"),
             label(x0, 191, "Vacancy lower", 15, fill="#2b5771"),
             label(x1, 191, "Interstitial lower", 15, fill="#764c29", anchor="end")]
    for index, (key, caption) in enumerate(COHORTS.items()):
        y = y0 + (index + 0.5) * (y1 - y0) / len(COHORTS)
        value = gaps[key]
        color = "#2b5771" if value < 0 else "#86592e"
        parts.extend((label(18, y + 5, caption, 15, weight=700 if key == "pooled" else 400),
                      line(x(0), y, x(value), y, color, width=1.15),
                      dot(x(value), y, 5.5, color, stroke="#fffefa", width=1.3)))
    parts.append(line(x(0), y0, x(0), y1, "#6c7f84", dash="2 4"))
    parts.append(line(x0, y1, x1, y1, "#667a80"))
    for tick in (-40, 0, 40, 80):
        parts.extend((line(x(tick), y1, x(tick), y1 + 4, "#667a80"),
                      label(x(tick), 338, f"{tick}".replace("-", "−"), 15, fill=MUTED, anchor="middle")))
    parts.append(label(206, 366, "Vacancy − interstitial (meV/Mg)", 15, weight=650, anchor="middle"))
    return "".join(parts)


def analysis_panel(gaps):
    return "".join((panel("PACKAGE ENTRY POINT", "Start from supplied energies", analysis=True),
                    label(18, 94, "Balance compositions with a GaN", 16),
                    label(18, 116, "reservoir correction and compare.", 16),
                    line(18, 133, 332, 133, RULE),
                    label(18, 159, "Balanced gap  ·  k = 4  ·  298.15 K", 16, weight=700),
                    gap_chart(gaps)))


def load_sources():
    views = {view["key"]: view for view in json.loads(GEOMETRY_SOURCE.read_text(encoding="utf-8"))["views"]}
    for key, sha256 in GEOMETRY_HASHES.items():
        if views[key]["sha256"] != sha256:
            raise ValueError(f"Unexpected CIF provenance for {key}")
    if views["july3-vn"]["source"] != ENVIRONMENT_ID or len(views["supercell"]["atoms"]) != 360:
        raise ValueError("Unexpected geometry in accepted crystal-viewer payload")

    gaps = {}
    with GAP_SOURCE.open(encoding="utf-8", newline="") as source:
        for record in csv.DictReader(source):
            key = record["ensemble"]
            if key in COHORTS and int(record["k"]) == 4 and float(record["T_K"]) == 298.15:
                value = float(record["delta_balanced_Fnorm_eV_per_Mg"]) * 1000
                if key in gaps or not -40 < value < 80:
                    raise ValueError(f"Unexpected k=4 gap for {key}: {value}")
                gaps[key] = value
    if gaps.keys() != COHORTS.keys():
        raise ValueError("Accepted k=4 data must contain all three cohorts and the pooled records")
    return views["supercell"], views["july3-vn"], gaps


def render(panels, gaps, *, stacked):
    width, height = (376, 1382) if stacked else (1124, 513)
    layout = [(13, 106), (13, 532), (13, 958)] if stacked else [(13, 92), (387, 92), (761, 92)]
    headline = (label(18, 43, "From Mg defects", 29, weight=750) + label(18, 76, "to balanced energies", 29, weight=750)
                if stacked else label(19, 58, TITLE, 38, weight=750))
    values = ", ".join(f"{caption} {gaps[key]:+.1f}" for key, caption in COHORTS.items())
    description = ("A 360-atom wurtzite GaN parent seeds two Mg compensation recipes. Per recipe unit, three Mg "
                   "replace Ga and one N site is left empty, or two Mg replace Ga and an extra Mg is inserted. "
                   "A highlighted local Mg environment illustrates the input to pretrained MACE, which gives total energy and "
                   "atomic forces. Batch 2 and Batch 3 use single-point energies on archived relaxed geometries. "
                   "Batch 1 energies are historical. The package starts at supplied total energies. After GaN "
                   f"reservoir balancing, the vacancy-minus-interstitial gaps at k=4 and 298.15 K are {values} "
                   "meV per Mg. Negative gaps favor the vacancy mechanism in these sampled comparisons.")
    gradients = "".join(
        f'<radialGradient id="atom-{species}" cx="35%" cy="28%" r="74%">'
        f'<stop offset="0" stop-color="#fffefa"/><stop offset="0.37" stop-color="{color}"/>'
        f'<stop offset="1" stop-color="{color}"/></radialGradient>'
        for species, color in ELEMENTS.items()
    )
    arrows = []
    for (x, y), (next_x, next_y) in zip(layout, layout[1:]):
        if stacked:
            arrows.append(arrow(x + PANEL_WIDTH / 2, y + PANEL_HEIGHT + 6, x + PANEL_WIDTH / 2, next_y - 6))
        else:
            arrows.append(arrow(x + PANEL_WIDTH + 3, y + 54, next_x - 4, next_y + 54))
    body = "\n".join(translated(x, y, group) for (x, y), group in zip(layout, panels))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc" '
            'font-family="Arial, Helvetica, sans-serif">\n'
            f'<title id="title">{TITLE}</title>\n<desc id="desc">{escape(description)}</desc>\n'
            '<metadata>Original GaN project artwork. Verified sources and citation are documented in '
            'docs/mlip-workflow-figure.md. MACE method source: Batatia et al., NeurIPS 2022 (arXiv:2206.07697).'
            f'</metadata>\n<defs>{gradients}</defs>\n{rect(0, 0, width, height, PAPER, 15)}\n'
            f'{headline}\n{body}\n{"".join(arrows)}\n</svg>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    output = parser.parse_args().output_dir
    parent, environment, gaps = load_sources()
    panels = [structure_panel(parent), model_panel(environment), analysis_panel(gaps)]
    output.mkdir(parents=True, exist_ok=True)
    for name, stacked in (("mlip_workflow.svg", False), ("mlip_workflow_stacked.svg", True)):
        (output / name).write_text(render(panels, gaps, stacked=stacked), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
