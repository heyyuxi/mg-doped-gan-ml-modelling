"""Render the README cover from public coordinates and free-energy gap data.

Run from the repository root: python scripts/render_readme_hero.py
"""

import csv
import hashlib
import json
import math
from decimal import Decimal

from render_readme_visuals import INK, OUTPUT, ROOT, SOURCE, SOURCE_SHA256, TEAL, label, sub


WIDTH, HEIGHT = 2048, 768
PAPER, WASH, RULE, CLAY = "#faf8f2", "#edf4f0", "#c4d1ca", "#f6eee5"
COPPER = "#a5643b"
PALETTE = {
    "Ga": ("#e8dbc5", "#ab9678", "#8e795f", 10.0),
    "N": ("#b3cfdf", "#628ca9", "#496e8b", 8.1),
    "Mg": ("#e1ae8c", COPPER, "#89502f", 13.6),
}
AZIMUTH, ELEVATION = map(math.radians, (22, 12))
NEIGHBORHOOD_RADIUS = 4.0  # Angstroms in the stored relaxed Cartesian coordinates.
GAPS = ROOT / "examples/research_results/source_balanced_gap_298K.csv"
COHORTS = {"July1": "B1", "July2": "B2", "July3": "B3", "pooled": "Pooled"}
HEADLINE = "Exploring defect compensation through machine learning"
SUBTITLE = "An atomistic study of competing defect mechanisms in Mg-doped GaN"


def project(position, center):
    x, y, z = (p - c for p, c in zip(position, center))
    forward = math.cos(AZIMUTH) * x + math.sin(AZIMUTH) * y
    across = -math.sin(AZIMUTH) * x + math.cos(AZIMUTH) * y
    up = math.cos(ELEVATION) * z - math.sin(ELEVATION) * forward
    depth = math.cos(ELEVATION) * forward + math.sin(ELEVATION) * z
    return across, up, depth


def atom_panel(atoms, center, x, y, scale, radius_scale=1):
    projected = sorted(
        ((project(position, center), species) for species, *position in atoms),
        key=lambda atom: atom[0][2],
    )
    back, front = projected[0][0][2], projected[-1][0][2]
    for (across, up, depth), species in projected:
        radius = PALETTE[species][3] * radius_scale
        opacity = 0.65 + 0.35 * (depth - back) / (front - back)
        yield (
            f'<circle cx="{x + scale * across:.2f}" cy="{y - scale * up:.2f}" r="{radius:.2f}" '
            f'fill="url(#{species})" stroke="{PALETTE[species][2]}" stroke-width="{radius * .075:.2f}" '
            f'opacity="{opacity:.2f}"/>'
        )


def gap_panel():
    with GAPS.open(encoding="utf-8", newline="") as source:
        gaps = {
            row["ensemble"]: Decimal(row["delta_balanced_Fnorm_VN_minus_Mgi_eV"])
            for row in csv.DictReader(source)
            if row["k"] == "4" and Decimal(row["T_K"]) == Decimal("298.15")
        }
    zero, scale = 1756, Decimal(184)
    yield label(1530, 456, 31, "Composition-corrected gap", serif=True, bold=True)
    yield label(1530, 486, 25, f"F{sub('norm')}(V{sub('N')}) − F{sub('norm')}(Mg{sub('i')}) · eV/cell")
    yield label(1530, 529, 22, "k = 4 · 298.15 K")
    yield f'<path d="M{zero} 537V671" stroke="{INK}" stroke-width="2"/>'
    yield label(zero, 532, 20, "0", center=True)
    for y, (cohort, name) in zip((552, 586, 620, 654), COHORTS.items()):
        value = gaps[cohort]
        width = abs(value) * scale
        start = zero + min(value * scale, 0)
        color = COPPER if value < 0 else TEAL
        yield label(1530, y + 8, 23, name, bold=True)
        yield f'<rect x="{start:.2f}" y="{y - 10}" width="{width:.2f}" height="20" fill="{color}"/>'
        text = f"{value:+.4f}".replace("-", "−")
        yield (
            f'<text x="1998" y="{y + 8}" fill="{INK}" font-family="Segoe UI, Arial, sans-serif" '
            f'font-size="24" text-anchor="end">{text}</text>'
        )
    yield label(1530, 697, 24, "No robust preference", color=TEAL, bold=True)


def hero():
    payload = SOURCE.read_bytes()
    if hashlib.sha256(payload).hexdigest() != SOURCE_SHA256:
        raise ValueError("Public crystal viewer payload SHA-256 mismatch")
    view = next(view for view in json.loads(payload)["views"] if view["key"] == "july2-mgi")
    cell_center = [sum(column) / 2 for column in zip(*view["cell"])]
    center = min((atom[1:] for atom in view["atoms"] if atom[0] == "Mg"),
                 key=lambda position: math.dist(position, cell_center))
    neighborhood = [
        atom for atom in view["atoms"] if math.dist(atom[1:], center) <= NEIGHBORHOOD_RADIUS
    ]
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="title description">',
        f'<title id="title">{HEADLINE}</title>',
        f'<desc id="description">{SUBTITLE}. The archived Batch 2 relaxed Mg-interstitial '
        'supercell and its illustrative 4 Å neighborhood show atom centers. Pretrained MACE '
        'estimated energies and forces in the original modelling. The public analysis uses '
        'supplied energies. The composition-corrected gaps have mixed signs across batches.</desc>',
        f'<!-- Public view {view["key"]}, CIF {view["source"]}, SHA-256 {view["sha256"]} -->',
        '<defs>',
    ]
    for species, (light, dark, _, _) in PALETTE.items():
        elements.append(
            f'<radialGradient id="{species}" cx="34%" cy="28%" r="74%">'
            f'<stop stop-color="{light}"/><stop offset="1" stop-color="{dark}"/></radialGradient>'
        )
    elements.extend([
        '</defs>',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{PAPER}"/>',
        f'<rect x="795" y="98" width="687" height="620" fill="{WASH}" stroke="{RULE}"/>',
        f'<rect x="1506" y="98" width="516" height="294" fill="#f2f6f1" stroke="{RULE}"/>',
        f'<rect x="1506" y="415" width="516" height="303" fill="{CLAY}" stroke="{RULE}"/>',
        f'<path d="M770 98V718" stroke="{RULE}" stroke-width="2"/>',
        label(46, 188, 66, "Exploring defect", serif=True),
        label(46, 265, 66, "compensation through", serif=True),
        label(46, 342, 66, "machine learning", serif=True),
        label(49, 411, 31, "An atomistic study of competing defect"),
        label(49, 450, 31, "mechanisms in Mg-doped GaN"),
        f'<path d="M49 520H721" stroke="{RULE}" stroke-width="2"/>',
        label(49, 580, 26, "Construction bookkeeping only", color=TEAL, bold=True),
        label(49, 652, 44, f"V{sub('N')} + 3 Mg{sub('Ga')}", serif=True),
        label(301, 650, 25, "versus"),
        label(398, 652, 44, f"Mg{sub('i')} + 2 Mg{sub('Ga')}", serif=True),
        '<g id="supercell">',
        *atom_panel(view["atoms"], cell_center, 1138.5, 364, 24),
        '</g>',
        label(1138.5, 629, 29, "Archived relaxed supercell", serif=True, center=True),
        label(1138.5, 662, 23, "Batch 2 · Mg-interstitial sample 1", center=True),
    ])
    for x, species in zip((1014, 1118, 1215), PALETTE):
        elements.extend([
            f'<circle cx="{x}" cy="689" r="8" fill="url(#{species})" stroke="{PALETTE[species][2]}"/>',
            label(x + 15, 696, 21, species),
        ])
    elements.extend([
        label(1530, 139, 24, "Original energy and force modelling", serif=True, bold=True),
        '<g id="neighborhood">',
        *atom_panel(neighborhood, center, 1632, 227, 19, 0.72),
        '</g>',
        f'<path d="M1724 222h32m-9-8 9 8-9 8" fill="none" stroke="{TEAL}" stroke-width="2"/>',
        f'<rect x="1771" y="175" width="227" height="87" fill="{WASH}" stroke="{RULE}"/>',
        label(1884.5, 208, 23, "Pretrained", color=TEAL, center=True),
        label(1884.5, 242, 31, "MACE", color=TEAL, bold=True, center=True),
        label(1632, 316, 22, f"{NEIGHBORHOOD_RADIUS:g} Å neighborhood", center=True),
        label(1632, 341, 20, "Same structure · illustrative", center=True),
        label(1884.5, 318, 28, f"E · F{sub('i')} = −∇{sub('i')} E", serif=True, center=True),
        label(1530, 374, 23, "Public analysis starts from supplied energies", bold=True),
        *gap_panel(),
        '</svg>',
        '',
    ])
    return "\n".join(elements)


if __name__ == "__main__":
    (OUTPUT / "readme_editorial_hero.svg").write_text(hero(), encoding="utf-8", newline="\n")
