"""Render verified GaN construction and representative CIF views for the README.

Requires ASE and Matplotlib in a local rendering environment. The script reads
the three CIFs supplied by the caller, verifies their accepted SHA-256 values,
and writes figures only to the requested output directory. It performs no
energy calculation, site inference, or model evaluation.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from ase.build import make_supercell
from ase.io import read
from matplotlib.colors import to_rgb
from matplotlib.patches import Circle, ConnectionPatch, FancyArrowPatch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


EXPECTED_SHA256 = {
    "parent": "A9104E9148FF390E8069107631932F92E98DA91D23C7D57253D652E59C5A196F",
    "vn": "B2929ACEBED760B87D6627E87BC76DDB1A7A1D5A79C347CBEBCE44047CEF19D9",
    "mgi": "02FDCB4D01ABD95C5F5D616B711426A8410E941A6522D17697AA2309AC4BC1E2",
}
ELEMENT_COLORS = {"Ga": "#9b8c72", "N": "#4c89b8", "Mg": "#e87942"}
ELEMENT_RADII = {"Ga": 0.42, "N": 0.34, "Mg": 0.43}
PROJECTION_COLORS = {"Ga": "#b7a587", "N": "#5684a6", "Mg": "#f28042"}
CELL_EDGES = ((0, 1), (0, 2), (0, 3), (1, 4), (1, 5), (2, 4),
              (2, 6), (3, 5), (3, 6), (4, 7), (5, 7), (6, 7))
BASIS = np.array([[1, 1, 0], [-1, 1, 0], [0, 0, 1]], dtype=int)
SUPERCELL = np.diag([5, 3, 3])
LIGHT = np.array([-0.45, -0.55, 0.70])
LIGHT /= np.linalg.norm(LIGHT)


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent-cif", required=True, type=Path)
    parser.add_argument("--vn-cif", required=True, type=Path)
    parser.add_argument("--mgi-cif", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    return parser.parse_args()


def verify_and_read(name: str, path: Path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest().upper()
    if digest != EXPECTED_SHA256[name]:
        raise ValueError(f"{name} CIF SHA-256 mismatch: {digest}")
    return read(path)


def _sphere_mesh(center: np.ndarray, radius: float, resolution: int = 20):
    theta = np.linspace(0, 2 * np.pi, resolution + 1)
    phi = np.linspace(0, np.pi, resolution + 1)
    vertices = []
    normals = []
    for j in range(len(phi) - 1):
        for i in range(len(theta) - 1):
            corners = []
            for jj, ii in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)):
                n = np.array([
                    np.sin(phi[jj]) * np.cos(theta[ii]),
                    np.sin(phi[jj]) * np.sin(theta[ii]),
                    np.cos(phi[jj]),
                ])
                corners.append(center + radius * n)
            vertices.append(corners)
            normal = np.mean([p - center for p in corners], axis=0)
            normal /= np.linalg.norm(normal)
            normals.append(normal)
    return vertices, normals


def draw_atoms(ax, positions: np.ndarray, symbols: list[str]):
    faces = []
    facecolors = []
    for position, symbol in zip(positions, symbols):
        verts, normals = _sphere_mesh(position, ELEMENT_RADII[symbol])
        base = np.array(to_rgb(ELEMENT_COLORS[symbol]))
        for polygon, normal in zip(verts, normals):
            illumination = 0.56 + 0.44 * max(0.0, float(np.dot(normal, LIGHT)))
            faces.append(polygon)
            facecolors.append(np.clip(base * illumination, 0, 1))
    ax.add_collection3d(Poly3DCollection(
        faces, facecolors=facecolors, edgecolors="none", linewidths=0,
        antialiased=True, zsort="average",
    ))


def cell_corners(cell: np.ndarray):
    a, b, c = cell
    return np.array([
        np.zeros(3), a, b, c, a + b, a + c, b + c, a + b + c,
    ])


def draw_cell(ax, cell: np.ndarray):
    corners = cell_corners(cell)
    for a, b in CELL_EDGES:
        ax.plot(*corners[[a, b]].T, color="#55616d", lw=0.9, alpha=0.72)


def repeat_face_segments():
    """Return fractional subdivision lines on the six exterior repeat faces."""
    segments = []
    for divided, count in enumerate(SUPERCELL.diagonal()):
        for fixed in range(3):
            if fixed == divided:
                continue
            varying = 3 - divided - fixed
            for index in range(1, count):
                for face in (0, 1):
                    start = [0.0, 0.0, 0.0]
                    start[divided] = index / count
                    start[fixed] = face
                    end = start.copy()
                    end[varying] = 1
                    segments.append((start, end))
    return segments


def draw_construction_axes(ax, cell: np.ndarray):
    for label, vector, color in zip("abc", cell, ("#a14931", "#08716b", "#365fa3")):
        ax.plot(*np.array([np.zeros(3), 0.27 * vector]).T, color=color, lw=1.9)
        ax.text(*(1.07 * vector), label, color=color, fontsize=11, weight="bold")


def style_3d(ax, positions: np.ndarray, cell: np.ndarray | None = None,
             padding: float = 1.0, view=(23, -54)):
    bounds = [positions]
    if cell is not None:
        bounds.append(cell_corners(cell))
    all_points = np.concatenate(bounds)
    low = all_points.min(axis=0) - padding
    high = all_points.max(axis=0) + padding
    ax.set_xlim(low[0], high[0])
    ax.set_ylim(low[1], high[1])
    ax.set_zlim(low[2], high[2])
    ax.set_box_aspect(np.maximum(high - low, 1e-6))
    ax.view_init(elev=view[0], azim=view[1])
    ax.set_axis_off()
    ax.set_proj_type("ortho")


def construction_figure(parent, orthogonal, supercell, output: Path):
    fig = plt.figure(figsize=(16, 6.4), facecolor="white")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.88, bottom=0.12, wspace=0.05)
    stages = [
        (parent, "01 · HEXAGONAL PARENT", "Ga₂N₂ · 4 atoms", "a = b · γ = 120°"),
        (orthogonal, "02 · ORTHORHOMBIC BASIS", "Ga₄N₄ · 8 atoms", "M = [[1,1,0], [−1,1,0], [0,0,1]]"),
        (supercell, "03 · SAMPLING SUPERCELL", "Ga₁₈₀N₁₈₀ · 360 atoms", "5 × 3 × 3 along orthorhombic a, b, c"),
    ]
    for i, (atoms, heading, detail, transform) in enumerate(stages):
        ax = fig.add_subplot(1, 3, i + 1, projection="3d")
        ax.set_position([0.005 + i * 0.33, 0.16, 0.325, 0.73])
        pos = atoms.get_positions()
        draw_atoms(ax, pos, atoms.get_chemical_symbols())
        cell = np.asarray(atoms.cell)
        if i == 2:
            for segment in repeat_face_segments():
                ax.plot(*(np.asarray(segment) @ cell).T, color="#477e78", lw=0.65, alpha=0.42)
        draw_cell(ax, cell)
        draw_construction_axes(ax, cell)
        style_3d(ax, pos, cell,
                 padding=0.65 if len(atoms) < 20 else 0.55)
        ax.text2D(0.02, 0.96, heading, transform=ax.transAxes,
                  fontsize=11, fontweight="bold", color="#18323f", va="top")
        ax.text2D(0.02, 0.08, f"{detail}\n{transform}", transform=ax.transAxes,
                  fontsize=10, color="#35434d", va="bottom", linespacing=1.45)
    for x in (0.325, 0.655):
        fig.add_artist(FancyArrowPatch(
            (x - 0.035, 0.51), (x + 0.035, 0.51), transform=fig.transFigure,
            arrowstyle="-|>", mutation_scale=22, linewidth=2.2, color="#c44e00",
            zorder=100,
        ))
    fig.suptitle("From the hexagonal GaN cell to the 360-atom model", x=0.5,
                 y=0.995, fontsize=17, fontweight="bold", color="#18323f")
    fig.text(0.5, 0.015,
             "The basis determinant is 2; the subsequent (5, 3, 3) repeat gives 180 Ga and 180 N sites. "
             "Orthorhombic angles are 90°; the three cell lengths are unequal.",
             ha="center", fontsize=10, color="#35434d")
    fig.savefig(output, dpi=220, facecolor="white", bbox_inches="tight")
    plt.close(fig)


def projection_camera(view):
    elev, azim = np.radians(view)
    right = np.array([-np.sin(azim), np.cos(azim), 0])
    toward = np.array([np.cos(elev) * np.cos(azim), np.cos(elev) * np.sin(azim), np.sin(elev)])
    return np.array([right, np.cross(toward, right), toward])


def draw_projection(ax, positions, symbols, *, view, cell=None, radius_scale=1.0, guides=False):
    """Project actual Cartesian coordinates and draw disks from back to front."""
    camera = projection_camera(view)
    projected = positions @ camera.T
    bounds = projected
    if cell is not None:
        corners = cell_corners(cell) @ camera.T
        for a, b in CELL_EDGES:
            ax.plot(*corners[[a, b], :2].T, color="#596770" if guides else "#8b9ba8", lw=1, zorder=0)
        if guides:
            for segment in repeat_face_segments():
                projected_segment = np.asarray(segment) @ cell @ camera.T
                ax.plot(*projected_segment[:, :2].T, color="#477e78", lw=0.65,
                        linestyle=(0, (3, 2)), alpha=0.65, zorder=0)
        bounds = np.vstack([bounds, corners])
    for order, i in enumerate(np.argsort(projected[:, 2]), start=1):
        symbol = symbols[i]
        x, y = projected[i, :2]
        radius = ELEMENT_RADII[symbol] * radius_scale * (1.35 if symbol == "Mg" else 1)
        outline = "#7f3414" if symbol == "Mg" else "#42525b"
        ax.add_patch(Circle((x, y), radius, facecolor=PROJECTION_COLORS[symbol],
                            edgecolor=outline, linewidth=0.65, zorder=order * 2))
        ax.add_patch(Circle((x - 0.25 * radius, y + 0.25 * radius), 0.36 * radius,
                            facecolor="white", edgecolor="none", alpha=0.30,
                            zorder=order * 2 + 1))
    padding = 0.65 * radius_scale
    ax.set_xlim(bounds[:, 0].min() - padding, bounds[:, 0].max() + padding)
    ax.set_ylim(bounds[:, 1].min() - padding, bounds[:, 1].max() + padding)
    ax.set_aspect("equal")
    ax.set_axis_off()


def element_legend(fig):
    handles = [plt.Line2D([], [], ls="", marker="o", label=element, markersize=10,
                          markerfacecolor=color, markeredgecolor="#42525b")
               for element, color in PROJECTION_COLORS.items()]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 0.01), fontsize=13)


def draw_recipe(ax, substitution_count, *, vacancy):
    """Draw symbol keys for the two recipe components without assigning sites."""
    ax.set(xlim=(0, 6.6), ylim=(0, 2.65), aspect="equal")
    ax.set_axis_off()
    for x, color, edge, linestyle, symbol, label in (
        (1.65, PROJECTION_COLORS["Mg"], "#7f3414", "-",
         rf"{substitution_count} $\mathrm{{Mg}}_{{\mathrm{{Ga}}}}$", "Mg replaces Ga"),
        (4.95, "white" if vacancy else PROJECTION_COLORS["Mg"],
         "#456882" if vacancy else "#7f3414", "--" if vacancy else "-",
         r"$V_{\mathrm{N}}$" if vacancy else r"$\mathrm{Mg}_{\mathrm{i}}$",
         "N site is empty" if vacancy else "Mg between host sites"),
    ):
        ax.add_patch(Circle((x, 2.10), 0.32, facecolor=color, edgecolor=edge,
                            linestyle=linestyle, linewidth=2))
        ax.text(x, 1.43, symbol, ha="center", va="center", fontsize=17, color="#18323f")
        ax.text(x, 0.84, label, ha="center", va="center", fontsize=11, color="#35434d")
    ax.text(3.3, 2.10, "+", ha="center", va="center", fontsize=15, color="#35434d")


def mechanism_figure(vn, mgi, output: Path):
    fig, axes = plt.subplots(2, 3, figsize=(12.4, 8.6), facecolor="white",
                             gridspec_kw={"width_ratios": [1.08, 0.84, 1.14]})
    fig.subplots_adjust(left=0.045, right=0.98, top=0.81, bottom=0.14, wspace=0.16, hspace=0.31)
    ink, muted, accent = "#18323f", "#35434d", "#9b461f"
    fig.text(0.045, 0.965, "Two Mg compensation mechanisms", fontsize=23,
             weight="bold", color=ink, va="top")
    fig.text(0.045, 0.91, "Batch 3 · archived initial CIFs · k = 4, sample 1000",
             fontsize=13, color=muted, va="top")
    for axis, title in zip(axes[0], ("Full CIF and cell", "Magnified neighborhood", "Recipe schematic")):
        position = axis.get_position(original=True)
        fig.text(position.x0 + position.width / 2, 0.865, title, ha="center",
                 fontsize=14, weight="bold", color=ink)

    view = (21, -55)
    camera = projection_camera(view)
    radius = 5.0
    for (overview, inset, recipe), atoms, title, count, vacancy in zip(
        axes, (vn, mgi), ("Nitrogen vacancy · Ga₁₆₈Mg₁₂N₁₇₆", "Mg interstitial · Ga₁₇₂Mg₁₂N₁₈₀"),
        (3, 2), (True, False),
    ):
        positions = atoms.positions
        symbols = np.asarray(atoms.get_chemical_symbols())
        cell = np.asarray(atoms.cell)
        magnesium = positions[symbols == "Mg"]
        center = magnesium[np.argmin(np.linalg.norm(magnesium - cell.sum(axis=0) / 2, axis=1))]
        relative = positions - center
        local = np.linalg.norm(relative, axis=1) <= radius
        projected_center = (center @ camera.T)[:2]
        draw_projection(overview, positions, symbols, view=view, cell=cell, guides=True)
        overview.set_title(title, fontsize=12.5, color=ink, pad=2, weight="bold")
        overview.add_patch(Circle(projected_center, radius, fill=False, edgecolor=accent,
                                  linewidth=1.6, zorder=1000))
        axes_origin = np.array([overview.get_xlim()[0] + 1.85, overview.get_ylim()[0] + 0.15])
        for axis, direction, color in zip("abc", cell, ("#a14931", "#08716b", "#365fa3")):
            offset = (2.25 * direction / np.linalg.norm(direction) @ camera.T)[:2]
            overview.plot(*np.stack([axes_origin, axes_origin + offset]).T,
                          color=color, lw=1.1, zorder=1001)
            overview.text(*(axes_origin + 1.22 * offset), axis, color=color,
                          fontsize=11, weight="bold", zorder=1002, ha="center", va="center")
        draw_projection(inset, relative[local], symbols[local], view=view, radius_scale=1.05)
        inset.set(xlim=(-5.65, 5.65), ylim=(-5.65, 5.65))
        inset.add_patch(Circle((0, 0), radius, fill=False, edgecolor=accent,
                               linewidth=1.2, zorder=1000))
        inset.plot([2.4, 4.4], [-5.35, -5.35], color=ink, lw=1.4)
        inset.text(3.4, -5.2, "2 Å", ha="center", va="bottom", color=ink, fontsize=10)
        fig.add_artist(ConnectionPatch(
            xyA=projected_center + (radius, 0), coordsA=overview.transData,
            xyB=(-radius, 0), coordsB=inset.transData, arrowstyle="-",
            color=accent, lw=1.05, alpha=0.85, zorder=999,
        ))
        draw_recipe(recipe, count, vacancy=vacancy)

    handles = [plt.Line2D([], [], ls="", marker="o", label=element, markersize=9,
                          markerfacecolor=color, markeredgecolor="#42525b")
               for element, color in PROJECTION_COLORS.items()]
    handles.extend((
        plt.Line2D([], [], color="#596770", label="CIF cell edge"),
        plt.Line2D([], [], color="#477e78", ls="--", label="5 × 3 × 3 parent reference"),
    ))
    fig.legend(handles=handles, loc="lower center", ncol=5, frameon=False,
               bbox_to_anchor=(0.5, 0.067), fontsize=11.5)
    fig.text(0.5, 0.045, "Circles mark a 5 Å radius around a selected Mg atom. "
             "Schematic symbols have no assigned CIF sites.",
             ha="center", fontsize=11, color=muted)
    fig.savefig(output, dpi=260, facecolor="white")
    plt.close(fig)


def hero_figure(vn, output: Path):
    fig, ax = plt.subplots(figsize=(7.8, 4.3), facecolor="white")
    fig.subplots_adjust(left=0.02, right=0.98, top=0.98, bottom=0.12)
    draw_projection(ax, vn.get_positions(), vn.get_chemical_symbols(),
                    view=(17, -36), cell=np.asarray(vn.cell))
    element_legend(fig)
    fig.savefig(output, dpi=200, facecolor="white", bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)


def main():
    args = arguments()
    parent = verify_and_read("parent", args.parent_cif)
    vn = verify_and_read("vn", args.vn_cif)
    mgi = verify_and_read("mgi", args.mgi_cif)
    if len(parent) != 4 or parent.get_chemical_formula() != "Ga2N2":
        raise ValueError("parent CIF must contain the accepted four-atom Ga2N2 cell")
    orthogonal = make_supercell(parent, BASIS, wrap=True)
    supercell = make_supercell(orthogonal, SUPERCELL, wrap=True)
    if (len(orthogonal), len(supercell)) != (8, 360):
        raise ValueError("verified basis and supercell did not produce 8 and 360 atoms")
    if not np.allclose(orthogonal.cell.angles(), 90, atol=1e-6):
        raise ValueError("basis transform did not produce right angles")
    if np.allclose(orthogonal.cell.lengths(), orthogonal.cell.lengths()[0], atol=1e-6):
        raise ValueError("orthorhombic lengths unexpectedly appear equal")
    if not np.allclose(supercell.cell.lengths(), [15.944652, 16.57016842, 15.57707175], atol=1e-6):
        raise ValueError("supercell lengths do not match accepted transform evidence")
    if (len(vn), vn.get_chemical_formula()) != (356, "Ga168Mg12N176"):
        raise ValueError("VN CIF differs from the accepted July3 k=4 sample")
    if (len(mgi), mgi.get_chemical_formula()) != (364, "Ga172Mg12N180"):
        raise ValueError("Mgi CIF differs from the accepted July3 k=4 sample")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    hero_figure(vn, args.output_dir / "crystal_hero.png")
    construction_figure(parent, orthogonal, supercell, args.output_dir / "crystal_construction.png")
    mechanism_figure(vn, mgi, args.output_dir / "defect_mechanisms.png")
    for path in sorted(args.output_dir.glob("*.png")):
        print(f"{path.name}\t{path.stat().st_size}")


if __name__ == "__main__":
    main()
