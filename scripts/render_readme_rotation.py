"""Render the README camera rotation from the public coordinates with Pillow.

Run from the repository root: python scripts/render_readme_rotation.py
The checked-in GIF was encoded with Pillow 13.0.0.
"""

import argparse
import hashlib
import json
import math
from collections import Counter
from itertools import product
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from render_readme_visuals import ELEMENTS, INK, LINE, OUTPUT, PAPER, SOURCE, SOURCE_SHA256, WASH


SIZE = (672, 350)
SUPERSAMPLE = 2
PIXELS_PER_ANGSTROM = 9.5
ELEVATION = math.radians(26)
FRAMES = 30


def load_pair():
    payload = SOURCE.read_bytes()
    if hashlib.sha256(payload).hexdigest() != SOURCE_SHA256:
        raise ValueError("Public crystal viewer payload SHA-256 mismatch")
    views = {view["key"]: view for view in json.loads(payload)["views"]}
    pair = []
    for key, title, ga, n in (
        ("initial-vn", "Nitrogen vacancy", 168, 176),
        ("initial-mgi", "Mg interstitial", 172, 180),
    ):
        view = views[key]
        counts = Counter(atom[0] for atom in view["atoms"])
        if (view["role"], view["cohort"], counts) != ("initial", "July3", {"Ga": ga, "Mg": 12, "N": n}):
            raise ValueError(f"Unexpected metadata or composition for {key}")
        cell = view["cell"]
        if any(cell[i][j] != 0 for i in range(3) for j in range(3) if i != j):
            raise ValueError(f"Expected orthorhombic cell for {key}")
        pair.append((title, tuple(cell[i][i] for i in range(3)), view["atoms"]))
    if pair[0][1] != pair[1][1]:
        raise ValueError("Expected matching cell dimensions")
    return pair


def project(point, lengths, panel_x, azimuth):
    """Return pixel coordinates and depth under a shared orthographic camera."""
    x, y, z = (p - length / 2 for p, length in zip(point, lengths))
    horizontal = -math.sin(azimuth) * x + math.cos(azimuth) * y
    forward = math.cos(azimuth) * x + math.sin(azimuth) * y
    vertical = math.cos(ELEVATION) * z - math.sin(ELEVATION) * forward
    depth = math.cos(ELEVATION) * forward + math.sin(ELEVATION) * z
    return panel_x + horizontal * PIXELS_PER_ANGSTROM, 177 - vertical * PIXELS_PER_ANGSTROM, depth


def scaled(*values):
    return tuple(round(value * SUPERSAMPLE) for value in values)


def draw_cell(draw, lengths, atoms, panel_x, azimuth):
    corners = {
        bits: project(tuple(bit * length for bit, length in zip(bits, lengths)), lengths, panel_x, azimuth)
        for bits in product((0, 1), repeat=3)
    }
    near = max(corners, key=lambda bits: corners[bits][2])
    back, front = [], []
    for bits, (x, y, _) in corners.items():
        for axis, bit in enumerate(bits):
            if bit == 0:
                end = (*bits[:axis], 1, *bits[axis + 1:])
                visible = any(bits[i] == near[i] for i in range(3) if i != axis)
                (front if visible else back).append(scaled(x, y, *corners[end][:2]))
    for edge in back:
        draw.line(edge, fill="#a7bebe", width=2)
    points = (
        (project(position, lengths, panel_x, azimuth), species)
        for species, *position in atoms
    )
    for (x, y, _), species in sorted(points, key=lambda point: point[0][2]):
        base, highlight, shadow, radius = ELEMENTS[species]
        draw.ellipse(scaled(x - radius, y - radius, x + radius, y + radius), fill=base, outline=shadow)
        draw.ellipse(scaled(x - radius / 2, y - radius / 2, x, y), fill=highlight)
    for edge in front:
        draw.line(edge, fill="#526c72", width=3)


def frame(pair, azimuth, font):
    image = Image.new("RGB", scaled(*SIZE), PAPER)
    draw = ImageDraw.Draw(image)
    for (title, lengths, atoms), panel_x in zip(pair, (170, 502)):
        draw.rounded_rectangle(
            scaled(panel_x - 156, 12, panel_x + 156, 300),
            radius=20, fill=WASH, outline=LINE, width=2,
        )
        draw.text(scaled(panel_x, 35), title, fill=INK, font=font, anchor="mm")
        draw_cell(draw, lengths, atoms, panel_x, azimuth)
    for x, (symbol, (color, *_)) in zip((34, 107, 172), ELEMENTS.items()):
        draw.ellipse(scaled(x - 6, 317, x + 6, 329), fill=color)
        draw.text(scaled(x + 13, 324), symbol, fill=INK, font=font, anchor="lm")
    start = 485
    end = start + 5 * PIXELS_PER_ANGSTROM
    draw.line(scaled(start, 323, end, 323), fill=INK, width=3)
    for x in (start, end):
        draw.line(scaled(x, 317, x, 329), fill=INK, width=3)
    draw.text(scaled(end + 10, 324), "0.5 nm", fill=INK, font=font, anchor="lm")
    return image.resize(SIZE, Image.Resampling.LANCZOS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT / "readme_crystal_rotation.gif")
    args = parser.parse_args()
    pair = load_pair()
    font = ImageFont.load_default(size=22 * SUPERSAMPLE)
    start = math.radians(-54)
    rendered = [frame(pair, start + math.tau * i / FRAMES, font) for i in range(FRAMES)]
    palette = rendered[0].quantize(colors=32)
    indexed = [image.quantize(palette=palette, dither=Image.Dither.NONE) for image in rendered]
    # Return to the opening view and omit the GIF loop extension for one playback.
    indexed[0].save(
        args.output, save_all=True, append_images=[*indexed[1:], indexed[0]],
        duration=[120] * FRAMES + [500], optimize=True,
    )


if __name__ == "__main__":
    main()
