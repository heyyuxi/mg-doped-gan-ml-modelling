<p align="center">
  <img src="examples/showcase_visuals/gan-research-banner.webp" width="100%" alt="Mg-doped GaN research banner with an illustrative dithered atomic lattice">
</p>

<a name="machine-learning-based-atomistic-modelling-of-mg-doped-gan"></a>

<div align="center">

# Machine Learning-Assisted Atomistic Modelling of Mg-Doped GaN

</div>

<p align="center"><strong>English</strong> · <strong><a href="README.zh-CN.md">简体中文</a></strong></p>

<p align="center">
  <a href="https://heyyuxi.github.io/mg-doped-gan-ml-modelling/">Research site</a> ·
  <a href="#try-the-analysis">Quickstart</a> ·
  <a href="#methods">Methods</a>
</p>

<p align="center">
  <a href="https://github.com/heyyuxi/mg-doped-gan-ml-modelling/releases/tag/v0.1.0"><img src="https://img.shields.io/badge/Release-v0.1.0-0a5a57" alt="Release v0.1.0"></a>
  <a href="https://github.com/heyyuxi/mg-doped-gan-ml-modelling/actions/workflows/ci.yml?query=branch%3Amain"><img src="https://github.com/heyyuxi/mg-doped-gan-ml-modelling/actions/workflows/ci.yml/badge.svg?branch=main" alt="Tests and synthetic replay status on main"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Software-MIT-0a5a57" alt="MIT license for project software and software documentation"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.10%2B-0a5a57" alt="Declared minimum Python version 3.10"></a>
  <a href="https://proceedings.neurips.cc/paper_files/paper/2022/hash/4a36c3c51af11ed9f34615b81edb5bbc-Abstract-Conference.html"><img src="https://img.shields.io/badge/Method-pretrained%20MACE-0a5a57" alt="Pretrained MACE method used in the original modelling"></a>
</p>

<a href="https://heyyuxi.github.io/mg-doped-gan-ml-modelling/">
  <picture>
    <source media="(prefers-reduced-motion: no-preference)" type="image/webp" srcset="examples/showcase_visuals/gan-hero-preview.webp">
    <img src="examples/showcase_visuals/gan-hero-poster.png" alt="Recorded homepage preview: a rotating dithered GaN crystal with a cursor-controlled reveal of colored atom spheres and cell guides." width="1200">
  </picture>
</a>

*Recorded preview of the research homepage. Click to explore the live crystal.* [Explore the live research website](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/)

## At a glance

- **Research question** — Which of two defects that can offset Mg doping in gallium nitride (GaN) is energetically favored across the sampled configurations?
- **What the software does** — It starts from supplied total energies and compares the two mechanisms after accounting for their different compositions. The research comparison used **36,000 supplied energy records**.
- **What the samples show** — At nominal `k = 4` and 298.15 K, the sampled free-energy gap changes sign across batches, so this comparison shows no robust preference for either mechanism.
- **What you can replay** — The [public quickstart](#try-the-analysis) uses synthetic teaching data. Replaying the research comparison requires a compatible private energy ledger and reference energies. [Raw-energy replay guide](docs/showcase-raw-energy.md)

## Table of Contents

1. [TL;DR](#at-a-glance)
2. [Computational materials (DFT)](#exploring-materials-one-atom-at-a-time)
3. [Machine learning](#why-machine-learning)
4. [GaN defects](#why-compare-these-defects)
5. [How it works](#where-machine-learning-fits)
6. [Findings](#the-sampled-gap-changes-sign-across-batches)
7. [Interactive results](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results)
8. [3D structures](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#structures)
9. [What you can do with the synthetic data](#try-the-analysis)
10. [Methods and reproducibility](#methods)
11. [Energy provenance and limits](#energy-provenance-and-limits)
12. [Cover and structure notes](#figure-notes)
13. [Citation](#citation-and-release-scope)

## Exploring materials, one atom at a time

Change a few atoms in a crystal, and you can change the way a material conducts electricity, emits light, or responds to its surroundings. But knowing which atoms to change, where to place them, and what will happen next is a remarkably difficult problem.

Experimental science allows us to decide what to make, vary the conditions, measure material properties, and refine our understanding. Yet the number of possible atomic arrangements can be enormous. Exploring every possibility in the laboratory is rarely practical. Computational science offers a complementary approach. It gives us a virtual laboratory in which we can investigate materials before making them.

<p align="center">
  <img src="examples/showcase_visuals/readme_cleanroom.jpg" width="260" alt="Photolithography benches and instruments under yellow cleanroom lighting at Rochester Institute of Technology">
  <img src="examples/showcase_visuals/readme_pleiades.jpg" width="260" alt="A row of compute cabinets from NASA Ames’s Pleiades supercomputer">
</p>

*Photolithography at Rochester Institute of Technology and high-performance computing at NASA Ames. The photos illustrate experimental and computational facilities in materials research. [Cleanroom photo credit](IMAGE_CREDITS.md#cleanroom) · [Supercomputer photo credit](IMAGE_CREDITS.md#supercomputer).*

### Why machine learning?

Quantum mechanics provides a physical foundation for understanding how atoms interact. Density functional theory (DFT) is a widely used quantum-mechanical method for computing electronic structure. In practical calculations, approximations to electron interactions allow researchers to estimate energies and forces. As systems grow larger and the number of configurations increases, repeating these calculations becomes increasingly demanding. [Kohn and Sham](https://doi.org/10.1103/PhysRev.140.A1133) · [Atomistic foundation-model study](https://arxiv.org/abs/2401.00096)

Instead of solving the electronic structure problem for every new configuration, what if a model could learn from calculations that have already been performed?

This is the idea behind machine-learned interatomic potentials. By learning from quantum-mechanical reference data, these models can estimate energies and forces at lower computational cost, making it possible to investigate more configurations within their validated domain. The models make physics-based exploration more scalable by reusing information from the reference calculations. [Atomistic foundation-model study](https://arxiv.org/abs/2401.00096)

<picture>
  <source media="(max-width: 767px)" srcset="examples/showcase_visuals/dft_to_ml_stacked.svg">
  <img src="examples/showcase_visuals/dft_to_ml.svg" alt="General machine-learned potentials are trained using reference energies and forces, then applied to new structures. In this study, the original modelling used pretrained MACE for inference, and the public analysis starts from supplied total energies.">
</picture>

*Conceptual workflow. The upper panels show how DFT provides reference energies and forces, how an interatomic potential learns from them, and how the fitted model evaluates new configurations in its validated domain. The lower strip shows how the original modelling used pretrained MACE to estimate energies and forces, and how the public software analyzes supplied total energies.*

<a name="why-compare-these-defects"></a>

### When adding magnesium is not enough

Gallium nitride (GaN) is a semiconductor used in technologies ranging from blue LEDs to power electronics. When magnesium (Mg) substitutes for gallium (Ga), it acts as an acceptor and can help create mobile positive charge carriers, known as holes. This is an important step towards achieving p-type conductivity. [Blue LED research](https://doi.org/10.1063/1.111832) · [GaN power transistor research](https://doi.org/10.1109/TED.2007.908601) · [Defect compensation study](https://doi.org/10.1103/PhysRevB.93.165207)

<p align="center">
  <img src="examples/showcase_visuals/readme_gan_charger.jpg" width="270" alt="White Lazos GaN wall charger showing its USB-C and USB-A ports">
</p>

*A Lazos L-AC-G30 30 W wall charger, a commercial example of GaN in power electronics. [Manufacturer specifications](https://lazos-life.com/l-ac-g30/) · [Photo by Qurren, CC BY-SA 4.0, resized](IMAGE_CREDITS.md#gan-charger).*

However, the crystal does not always respond as intended. Other atomic-scale defects can counteract the effect of magnesium doping, a phenomenon known as defect compensation. Two possible mechanisms are **nitrogen vacancies** (V<sub>N</sub>), where nitrogen atoms are missing from their regular sites, and **magnesium interstitials** (Mg<sub>i</sub>), where extra magnesium atoms sit between regular sites. [Defect compensation study](https://doi.org/10.1103/PhysRevB.93.165207)

<picture>
  <source media="(max-width: 767px)" srcset="examples/showcase_visuals/gan_defect_compensation_stacked.svg">
  <img src="examples/showcase_visuals/gan_defect_compensation.svg" alt="Three abstract site-occupancy panels. Substitution puts Mg on a Ga site. One compensation panel shows a missing N atom, and the other shows an extra Mg atom between occupied sites.">
</picture>

*Abstract site occupancy. Taupe, blue and copper mark Ga, N and Mg. A blue outline marks an empty nitrogen site, and copper dashes highlight the change in each panel. Both compensation panels keep the same Mg substitution for comparison. The dots show occupancy only. For real geometries, see the [archived GaN configurations](#batch-3-initial-structures).*

[Archived initial coordinates](research/crystal-views.json) · [Static comparison and archive details](#batch-3-initial-structures) · [Rotation renderer](scripts/render_readme_rotation.py)

Which mechanism is energetically more favourable? Does the answer change with magnesium loading, temperature, or the atomic configurations we examine? Each mechanism can occur in many atomic arrangements, and changes to the local atomic surroundings can change the energy. The analysis therefore compares many sampled arrangements. The two recipes also change the cell composition differently, so the analysis accounts for GaN exchange before comparison.

<a name="where-machine-learning-fits"></a>

### From atoms to evidence

This project investigates these questions through machine learning-assisted atomistic modelling and statistical thermodynamics. The original modelling generated atomic configurations and used pretrained MACE on high-performance computing systems to estimate total energies and atomic forces from atom types and positions. The accompanying open-source software takes supplied total energies as its starting point and provides a reproducible workflow for comparing the two compensation mechanisms. [MACE method paper](https://proceedings.neurips.cc/paper_files/paper/2022/hash/4a36c3c51af11ed9f34615b81edb5bbc-Abstract-Conference.html) · [MACE-MPA-0 medium model](https://mace-docs.readthedocs.io/en/latest/guide/foundation_models.html)

Across 36,000 energy records and three sampling batches, the analysis examines which mechanism appears favourable and whether that preference is robust. Obtaining a result is only part of the challenge. Understanding how much we can trust it is equally important.

<picture>
  <source media="(max-width: 767px)" srcset="examples/showcase_visuals/mlip_workflow_stacked.svg">
  <img src="examples/showcase_visuals/mlip_workflow.svg" alt="A 360-atom GaN parent seeds two defect arrangements. Pretrained MACE estimates energy and forces from atom types and positions. The analysis begins with supplied energies and finds that the balanced gap changes sign across batches.">
</picture>

*Pretrained MACE estimates energies and forces in the original modelling. The downstream analysis compares the two defect mechanisms using supplied energies.*

[Wide workflow figure](examples/showcase_visuals/mlip_workflow.svg) · [Stacked workflow figure](examples/showcase_visuals/mlip_workflow_stacked.svg) · [Figure sources and reproduction](docs/mlip-workflow-figure.md)

## The sampled gap changes sign across batches

At nominal `k = 4` (12 Mg atoms per cell) and 298.15 K, the first two batches favor the interstitial mechanism and the third favors the vacancy mechanism. The table gives the atom-balanced normalized free-energy gap F<sub>norm</sub>(V<sub>N</sub>) − F<sub>norm</sub>(Mg<sub>i</sub>) in electronvolts per cell (eV/cell).

| Sample | Gap (eV/cell) |
| --- | ---: |
| Batch 1 | +0.7204 |
| Batch 2 | +0.7559 |
| Batch 3 | −0.3243 |
| Pooled | −0.1543 |

Positive gaps favor Mg<sub>i</sub> and negative gaps favor V<sub>N</sub> in the sampled comparison. At these conditions, a few configurations carry most of the statistical weight, with [weight effective sample sizes (ESS) near 1–2](examples/research_results/figure2_k4_sensitivity_ESS.png) in both mechanisms across the batches and pooled sample. With the sign reversal and concentrated weights, the samples show **no robust preference**.

[![Balanced gap across six nominal Mg loadings at 298.15 K, with Batch 1 and Batch 2 above zero and Batch 3 and Pooled below zero at k = 4](examples/interactive/accepted_gap_explorer.png)](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results)

*GaN-balanced free-energy gap across six nominal Mg loadings at 298.15 K.*

[Explore the interactive results](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results) · [Offline explorer](examples/interactive/accepted_gap_explorer.html) · [Interactive guide](examples/interactive/usage.md)

<a href="https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results">
  <picture>
    <source media="(prefers-reduced-motion: no-preference)" type="image/webp" srcset="examples/showcase_visuals/gan-browser-demo.webp">
    <img src="examples/showcase_visuals/gan-browser-poster.png" width="360" alt="Site recording showing a camera drag around the Batch 3 nitrogen-vacancy structure, then the Temperature and Pooled chart controls.">
  </picture>
</a>

*Research site demo. Dragging rotates the camera around the archived Batch 3 initial structure while atom positions stay fixed. The chart switches to Temperature and hides the Pooled series.* [View the static preview](examples/showcase_visuals/gan-browser-poster.png)

## Try the analysis

Clone or download this repository and run these commands from its root with Python 3.10+. The quickstart and [executed notebook](examples/notebooks/synthetic_raw_energy.ipynb) use invented teaching data.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install ".[plot]"
ganmg showcase raw-synthetic --outdir showcase-synthetic
```

In Windows PowerShell, use `.venv\Scripts\Activate.ps1` to activate the environment. The other commands are the same.

## Methods

**Supplied total energies → reference subtraction and GaN exchange → normalized finite-sample Boltzmann comparison → diagnostics and figures**

The workflow subtracts GaN and Mg<sub>3</sub>N<sub>2</sub> reference energies. At the same nominal `k`, V<sub>N</sub> and Mg<sub>i</sub> differ by `k` GaN formula units. The atom-balanced gap equals the raw normalized gap plus *k* × E<sub>GaN</sub>, with E<sub>GaN</sub> in eV per formula unit.

For `S` equally sampled configurations, the normalized free energy is F<sub>norm</sub> = F<sub>sum</sub> + k<sub>B</sub> *T* ln(*S*), where F<sub>sum</sub> is the Boltzmann log-sum over their energies. The weight effective sample size (ESS) measures how concentrated those weights are. [Figure methods and data availability](docs/research-figures.md) · [Raw-energy reproduction guide](docs/showcase-raw-energy.md)

### Energy provenance and limits

- **Batch 1** contains historical energies with unresolved provenance, checkpoint lineage and convergence.
- **Batches 2 and 3** have verified MACE-MPA-0 medium single-point energies evaluated on archived relaxed geometries.
- The supplied ledger has **36,000 energy records**, with 12,000 per batch. Batch 1, Batch 2 and Batch 3 correspond to source IDs `July1`, `July2` and `July3`. Pooled combines all three batches. Geometry and calculation lineage vary by batch.
- The same analysis can replay the research comparison with a compatible private ledger and reference energies via `ganmg showcase raw`. The full structure archive and model checkpoint are held separately. [Raw-energy input contract](docs/showcase-raw-energy.md#input-contract)

These finite-sample comparisons do not establish equilibrium, physical entropy, charged-defect thermodynamics, convergence, independent sampling or predictive accuracy.

[Analysis implementation](src/gan_mg/raw_showcase.py) · [Tests](tests) · [CI workflow](.github/workflows/ci.yml) · [Research page and local preview](research/README.md)

## Figure notes

The cover uses the archived relaxed Mg-interstitial supercell from Batch 2, sample 1, at nominal `k = 4`. Ga is tan, N is blue and Mg is copper. The inset shows atom centers within an illustrative 4 Å of a selected Mg in that structure, without bonds or site assignments. The MACE panel shows total energy `E` and atomic forces F<sub>i</sub> = −∇<sub>i</sub>E. The plot uses the [four signed gaps above](#the-sampled-gap-changes-sign-across-batches). [Public coordinates](research/crystal-views.json) · [Cover renderer](scripts/render_readme_hero.py)

The cover's recipes, V<sub>N</sub> + 3 Mg<sub>Ga</sub> and Mg<sub>i</sub> + 2 Mg<sub>Ga</sub>, count the defects introduced during construction. Mg<sub>Ga</sub> means Mg on a Ga site.

### Batch 3 initial structures

[![Two archived initial supercells at the same orientation and scale, with cell outlines and Ga in tan, N in blue and Mg in orange.](examples/showcase_visuals/readme_initial_structures.svg)](examples/showcase_visuals/readme_initial_structures.svg)

Both initial geometries come from Batch 3, nominal `k = 4`, sample 1000, in archive `July_2025_no_seed_batch_3`. The matching views use the same camera and scale. Ga is tan, N is blue and Mg is orange.

**Nitrogen vacancy, Ga<sub>168</sub>Mg<sub>12</sub>N<sub>176</sub>**\
`GaN_MgSub12_VN4_Sample1000_20250725_163201`

**Mg interstitial, Ga<sub>172</sub>Mg<sub>12</sub>N<sub>180</sub>**\
`GaN_MgSub8_MgInt4_Sample1000_20250726_201742`

[Explore the archived structures in 3D](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#structures) · [Public coordinate source](research/crystal-views.json) · [README figure renderer](scripts/render_readme_visuals.py)

### Crystal and defect structures

[![Hexagonal wurtzite GaN cell, orthorhombic cell and 360-atom parent supercell with repeat subdivisions](examples/showcase_visuals/crystal_construction.png)](examples/showcase_visuals/crystal_construction.png)

*The hexagonal wurtzite cell is transformed to an orthorhombic cell and repeated 5 × 3 × 3 to give the Ga<sub>180</sub>N<sub>180</sub> parent.*

The [archived comparison](examples/showcase_visuals/defect_mechanisms.png) shows the full cells and 5 Å neighborhoods around selected Mg sites. Its recipe schematic has no site assignments in the archived structures. [Open the archived vacancy view](examples/showcase_visuals/crystal_hero.png).

## Citation and release scope

This project builds on computational materials research conducted during Yuxi Zhang’s MSc in Materials and Molecular Modelling at University College London. The original research used pretrained MACE for atomistic modelling. The public project extends that work through reproducible analysis of supplied energies, visualization, and interactive exploration.

Cite the [software](CITATION.cff) by version and commit and the original research sources recorded with the data. Credit the MACE method and MACE-MPA-0 medium model. The [release scope and notices](docs/release-scope.md) describe the [MIT-licensed software and documentation](LICENSE), representative research assets and third-party terms.

## Using this work?

Cite the software or dataset using the citation information above. Use [GitHub Issues](https://github.com/heyyuxi/mg-doped-gan-ml-modelling/issues) for reproducibility reports, methodology questions, or proposed improvements.
