"""Assemble the scoped static research page using only repository files."""

import argparse
import json
from pathlib import Path
import re
import shutil

from render_accepted_gap_explorer import COHORT_LABELS, plotly_bundle, read_views


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "research"
REPOSITORY_LINK = re.compile(r'href="\.\./([^"]+)" data-repository')
SITE_FILES = (
    "style.css",
    "observatory.css",
    "hero-motion.js",
    "observatory-ui.js",
    "crystal-viewer.js",
    "crystal-views.json",
    "vendor/3Dmol-min.js",
    "vendor/3Dmol-min.js.LICENSE.txt",
    "vendor/3Dmol-LICENSE.txt",
    "vendor/Plotly-LICENSE.txt",
    "vendor/Plotly-THIRD-PARTY-NOTICES.txt",
)
ASSETS = (
    "examples/showcase_visuals/crystal_hero.png",
    "examples/showcase_visuals/defect_mechanisms.png",
    "examples/showcase_visuals/crystal_construction.png",
    "examples/showcase_visuals/mlip_workflow.svg",
    "examples/showcase_visuals/mlip_workflow_stacked.svg",
    "examples/interactive/accepted_gap_explorer.html",
    "examples/interactive/accepted_gap_explorer.png",
    # Preserve existing public evidence permalinks.
    "examples/interactive/k4_cohort_gap.html",
    "examples/interactive/k4_cohort_gap.png",
    "examples/interactive/k4_relaxed_structures.chemiscope.json.gz",
    "examples/research_results/figure1_balancing_composition.png",
    "examples/research_results/figure2_k4_sensitivity_ESS.png",
    "examples/research_results/figure3_k4_temperature_gap.png",
    "examples/research_results/source_balanced_gap_298K.csv",
    "examples/research_results/source_k4_cohort_sensitivity.csv",
    "examples/research_results/source_k4_ESS_298K.csv",
    "examples/raw_energy_showcase/results/pooled_fnorm_vs_nominal_mg.png",
)
THEMED_EXPLORER = "examples/interactive/observatory_gap_explorer.html"
POINT_TABLES = "<!-- OBSERVATORY_POINT_TABLES -->"


def point_tables(views: dict) -> str:
    headings = (
        "Cohort", "Nominal k", "Temperature (K)", "Balanced gap (eV/cell)",
        "Raw gap (eV/cell)", "GaN correction (eV/cell)", "Balanced gap (eV/Mg)",
    )
    header = "".join(f'<th scope="col">{title}</th>' for title in headings)
    tables = []
    for view, caption in (
        ("loading", "Loading series at 298.15 K"),
        ("temperature", "Temperature series at nominal k = 4"),
    ):
        rows = []
        for trace in views[view]:
            label = COHORT_LABELS[trace["name"]]
            for gap, details in zip(trace["y"], trace["customdata"], strict=True):
                k, temperature, raw, correction, per_mg, *_ = details
                cells = f"<td>{k}</td><td>{temperature:.2f}</td>"
                cells += "".join(
                    f'<td data-value="{value}">{value:.6f}</td>'
                    for value in (gap, raw, correction, per_mg)
                )
                rows.append(f'<tr><th scope="row">{label}</th>{cells}</tr>')
        tables.append(
            f'<div class="point-table" role="region" aria-label="{caption}" tabindex="0">\n'
            f'<table class="evidence-table"><caption>{caption}</caption>\n'
            f'<thead><tr>{header}</tr></thead>\n<tbody>\n'
            + "\n".join(rows) + "\n</tbody></table>\n</div>"
        )
    return "\n".join(tables)


def stage(output: Path, repository_url: str | None, ref: str | None) -> None:
    html = (SITE / "index.html").read_text(encoding="utf-8")
    repo_paths = {target.split("#")[0] for target in REPOSITORY_LINK.findall(html)}
    for path in repo_paths:
        if not (ROOT / path).is_file():
            raise ValueError(f"Missing repository link target: {path}")

    if repository_url:
        def github_link(match: re.Match[str]) -> str:
            target = match.group(1)
            if target == "README.md":
                return f'href="{repository_url}"'
            return f'href="{repository_url}/blob/{ref}/{target}"'

        html = REPOSITORY_LINK.sub(github_link, html)
        repo_paths.clear()
    else:
        html = REPOSITORY_LINK.sub(r'href="\1"', html)

    html = re.sub(r'(href|src|srcset)="\.\./', r'\1="', html)
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError(f"Use a new or empty output directory: {output}")

    views = read_views()
    bundle = plotly_bundle()
    template = Path(__file__).with_name("render_observatory_gap.html").read_text(encoding="utf-8")
    chart = template.replace("@@DATA@@", json.dumps(views, separators=(",", ":"), allow_nan=False))
    html = html.replace(POINT_TABLES, point_tables(views))

    output.mkdir(parents=True, exist_ok=True)
    for filename in SITE_FILES:
        destination = output / filename
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SITE / filename, destination)
    for path in sorted(set(ASSETS) | repo_paths):
        destination = output / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, destination)
    (output / THEMED_EXPLORER).write_text(chart, encoding="utf-8", newline="\n")
    (output / "vendor/plotly.min.js").write_text(bundle, encoding="utf-8", newline="\n")
    (output / "index.html").write_text(html, encoding="utf-8", newline="\n")
    (output / ".nojekyll").touch()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="new or empty output directory")
    parser.add_argument("--repository-url", help="approved HTTPS GitHub repository URL for outbound code links")
    parser.add_argument("--ref", help="approved 40-character Git commit SHA for outbound file links")
    args = parser.parse_args()
    if args.repository_url or args.ref:
        if not re.fullmatch(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.repository_url or ""):
            parser.error("--repository-url must be an HTTPS GitHub repository URL without a trailing slash")
        if not re.fullmatch(r"[0-9a-f]{40}", args.ref or ""):
            parser.error("--ref must be the 40-character reviewed commit SHA")
    try:
        stage(args.output.resolve(), args.repository_url, args.ref)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Staged research page: {args.output / 'index.html'}")


if __name__ == "__main__":
    main()
