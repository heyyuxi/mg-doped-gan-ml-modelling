"""Render the offline gap explorer from the reviewed figure source tables.

The HTML reuses the Plotly.js bundle embedded in k4_cohort_gap.html.
Generating the static preview also requires Matplotlib.
"""

import argparse
import base64
import hashlib
import json
import math
import re
from pathlib import Path

from research_cohort_labels import COHORT_LABELS
from render_showcase_interactive import (
    BALANCED,
    COLORS,
    HOVER_COLUMNS,
    OUTPUT,
    ROOT,
    SOURCE,
    TEMPERATURES,
    plotly_notice,
    read_rows,
)

LOADINGS = tuple(range(1, 7))
REFERENCE_T = 298.15
REFERENCE_K = 4
GAP_COLUMNS = (BALANCED, *HOVER_COLUMNS)
REVIEWED = ROOT / "examples/research_results"
LOADING_SOURCE = REVIEWED / "source_balanced_gap_298K.csv"
ESS_SOURCE = REVIEWED / "source_k4_ESS_298K.csv"
PLOTLY_SHA256 = "a32e817bb121e9e89016ce4cee85ee3f1c66f6a6c95c4b53a5f488f77756d7a4"
BASENAME = "accepted_gap_explorer"
SYMBOLS = ("circle-open", "square-open", "diamond-open", "x")


def reviewed_values(path, dimensions, columns, expected):
    values = {}
    for row in read_rows(path):
        key = tuple(convert(row[name]) for name, convert in dimensions)
        point = tuple(float(row[name]) for name in columns)
        if key not in expected or key in values or not all(map(math.isfinite, point)):
            raise ValueError(f"Unexpected, duplicate, or nonfinite row in {path.name}: {key}")
        values[key] = point
    if missing := expected - values.keys():
        raise ValueError(f"Missing reviewed conditions in {path.name}: {sorted(missing)}")
    return values


def gap_values(path, loadings, temperatures):
    return reviewed_values(
        path,
        (("ensemble", str), ("k", int), ("T_K", float)),
        GAP_COLUMNS,
        {(cohort, k, t) for cohort in COLORS for k in loadings for t in temperatures},
    )


def read_views():
    loading = gap_values(LOADING_SOURCE, LOADINGS, (REFERENCE_T,))
    temperature = gap_values(SOURCE, (REFERENCE_K,), TEMPERATURES)
    ess = reviewed_values(
        ESS_SOURCE,
        (("ensemble", str), ("k", int), ("T_K", float), ("mechanism", str)),
        ("ESS", "S"),
        {(cohort, REFERENCE_K, REFERENCE_T, mechanism)
         for cohort in COLORS for mechanism in ("vn", "mgi")},
    )
    for cohort in COLORS:
        key = cohort, REFERENCE_K, REFERENCE_T
        if loading[key] != temperature[key]:
            raise ValueError(f"Reviewed gap tables disagree at their shared condition: {key}")

    views = {}
    for name, values in (("loading", loading), ("temperature", temperature)):
        traces = []
        for (cohort, color), symbol in zip(COLORS.items(), SYMBOLS):
            rows = sorted((k, t, *point) for (group, k, t), point in values.items() if group == cohort)
            context = []
            for k, t, _, raw, correction, per_mg in rows:
                details = [k, t, raw, correction, per_mg]
                for mechanism in ("vn", "mgi"):
                    details.extend(ess.get((cohort, k, t, mechanism), (None, None)))
                context.append(details)
            traces.append({
                "name": cohort,
                "marker": {"color": color, "symbol": symbol, "size": 11, "line": {"width": 2}},
                "x": [row[0 if name == "loading" else 1] for row in rows],
                "y": [row[2] for row in rows],
                "customdata": context,
            })
        views[name] = traces
    return views


def plotly_bundle():
    original = (OUTPUT / "k4_cohort_gap.html").read_text(encoding="utf-8")
    match = re.search(r"<script[^>]*>(/\*\*\n\* plotly\.js v3\.0\.1\n.*?)(?=</script>)", original, re.S)
    if not match or hashlib.sha256(match[1].encode("utf-8")).hexdigest() != PLOTLY_SHA256:
        raise ValueError("The Plotly.js bundle changed. Audit it before changing the pinned hash.")
    return match[1]


def write_preview(traces, path):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    figure, axes = plt.subplots(figsize=(8.4, 4.8), facecolor="white")
    figure.subplots_adjust(left=0.13, right=0.96, top=0.77, bottom=0.25)
    figure.text(0.13, 0.92, "GaN-balanced mechanism gap", fontsize=19,
                fontweight="bold", color="#18323f")
    figure.text(0.13, 0.85, "298.15 K  ·  F_norm(VN) − F_norm(Mgi)", fontsize=11, color="#405661")
    for trace, marker in zip(traces, ("o", "s", "D", "x")):
        axes.plot(trace["x"], trace["y"], marker=marker, ms=7, mew=1.6, mfc="none",
                  color=trace["marker"]["color"], linestyle="none", label=COHORT_LABELS[trace["name"]])
    axes.axhline(0, color="#657780", linewidth=1)
    axes.grid(axis="y", color="#dce5e8")
    axes.set_axisbelow(True)
    axes.spines[["top", "right"]].set_visible(False)
    axes.set(xlabel="Nominal loading k", ylabel="Balanced gap (eV/cell)",
             xticks=LOADINGS, xlim=(0.65, 6.35))
    axes.legend(loc="upper left", frameon=False, ncol=2)
    figure.text(0.13, 0.10, "Positive favors Mgi. Negative favors VN in the sampled comparison.",
                fontsize=10, color="#354751")
    figure.text(0.13, 0.055, "k = 1–6 corresponds to 3–18 Mg per 180 parent cation sites.",
                fontsize=10, color="#354751")
    figure.savefig(path, dpi=150)
    plt.close(figure)


def render(output):
    views = read_views()
    bundle = plotly_bundle()
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    output.mkdir(parents=True, exist_ok=True)
    preview = output / f"{BASENAME}.png"
    write_preview(views["loading"], preview)
    replacements = {
        **COHORT_LABELS,
        "LABELS": json.dumps(COHORT_LABELS, separators=(",", ":")),
        "PLOTLY": bundle,
        "NOTICES": plotly_notice(),
        "DATA": json.dumps(views, separators=(",", ":"), allow_nan=False),
        "PREVIEW": base64.b64encode(preview.read_bytes()).decode("ascii"),
    }
    html = re.sub(r"@@([A-Za-z0-9]+)@@", lambda match: replacements[match[1]], template)
    (output / f"{BASENAME}.html").write_text(html, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default=OUTPUT, type=Path)
    render(parser.parse_args().output_dir)
