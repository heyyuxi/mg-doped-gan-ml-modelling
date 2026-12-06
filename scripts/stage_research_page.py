"""Assemble the scoped static research page using only repository files."""

import argparse
from pathlib import Path
import re
import shutil


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "research"
REPOSITORY_LINK = re.compile(r'href="\.\./([^"]+)" data-repository')
SITE_FILES = (
    "style.css",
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

    output.mkdir(parents=True, exist_ok=True)
    for filename in SITE_FILES:
        destination = output / filename
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SITE / filename, destination)
    for path in sorted(set(ASSETS) | repo_paths):
        destination = output / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, destination)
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
