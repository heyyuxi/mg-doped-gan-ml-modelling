<p align="center">
  <img src="examples/showcase_visuals/gan_wordmark.svg" width="184" alt="Mg:GaN project wordmark">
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

![Editorial cover with a relaxed Mg-doped GaN supercell, an illustrative local neighborhood, a pretrained MACE schematic and a signed free-energy gap chart.](examples/showcase_visuals/readme_editorial_hero.svg)

## At a glance

- **Research question** — Which of two defects that can offset Mg doping in gallium nitride (GaN) is energetically favored across the sampled configurations?
- **What the software does** — It starts from supplied total energies and compares the two mechanisms after accounting for their different compositions. The research comparison used **36,000 supplied energy records**.
- **What you can replay** — The [public quickstart](#try-the-analysis) uses synthetic teaching data. Replaying the research comparison requires a compatible private energy ledger and reference energies. [Raw-energy replay guide](docs/showcase-raw-energy.md)

[Cover and structure notes](#figure-notes)

## Why compare these defects?

GaN is used in light-emitting diodes (LEDs) and in switches for power electronics. In GaN, a magnesium atom (Mg) that replaces gallium acts as an acceptor, helping create holes that carry positive charge. A **nitrogen vacancy** (V<sub>N</sub>), an empty nitrogen site, and an **Mg interstitial** (Mg<sub>i</sub>), an extra Mg atom between regular lattice sites, can both offset this effect. [Blue LED research](https://doi.org/10.1063/1.111832) · [GaN power transistor research](https://doi.org/10.1109/TED.2007.908601) · [Defect compensation study](https://doi.org/10.1103/PhysRevB.93.165207)

Each mechanism can occur in many atomic arrangements. Where the Mg atoms and defects sit changes their local surroundings and can change the energy, so comparing many sampled arrangements tells us more than comparing a single pair. The recipes also change the cell composition in different ways, so the analysis accounts for GaN exchange before comparing the two.

## The sampled gap changes sign across batches

At nominal `k = 4` (12 Mg atoms per cell) and 298.15 K, the first two batches favor the interstitial mechanism and the third favors the vacancy mechanism. The table gives the atom-balanced normalized free-energy gap `F_norm(VN) − F_norm(Mgi)` in electronvolts per cell (eV/cell).

| Sample | Gap (eV/cell) |
| --- | ---: |
| Batch 1 | +0.7204 |
| Batch 2 | +0.7559 |
| Batch 3 | −0.3243 |
| Pooled | −0.1543 |

Positive gaps favor Mg<sub>i</sub> and negative gaps favor V<sub>N</sub> in the sampled comparison. At these conditions, a few configurations carry most of the statistical weight, with [weight effective sample sizes (ESS) near 1–2](examples/research_results/figure2_k4_sensitivity_ESS.png) in both mechanisms across the batches and pooled sample. With the sign reversal and concentrated weights, the samples show **no robust preference**.

[![Balanced gap across six nominal Mg loadings at 298.15 K, with Batch 1 and Batch 2 above zero and Batch 3 and Pooled below zero at k = 4](examples/interactive/accepted_gap_explorer.png)](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results)

[Explore the interactive results](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results) · [Offline explorer](examples/interactive/accepted_gap_explorer.html) · [Interactive guide](examples/interactive/usage.md)

## Where machine learning fits

Experimental exploration involves choosing what to make, which conditions to vary and what to measure. Physics-based computation complements that work by probing what changes when atoms are arranged differently. Density functional theory (DFT) is a widely used quantum method for computing electronic structure, usually with approximations to how electrons interact. Calculations become more demanding as systems grow and must be repeated across the configurations being compared. [Kohn and Sham](https://doi.org/10.1103/PhysRev.140.A1133) · [Atomistic foundation-model study](https://arxiv.org/abs/2401.00096)

A machine-learned interatomic potential learns to estimate energies and atomic forces from quantum reference calculations. Once trained, it can reduce the cost of evaluating new arrangements within the range of systems and configurations where it has been validated. [Atomistic foundation-model study](https://arxiv.org/abs/2401.00096)

The original research at University College London (UCL) generated atomic configurations and used pretrained MACE on high-performance computing systems to estimate total energies and forces from the atom types and positions. The downstream analysis here takes supplied total energies as its starting point. [MACE method paper](https://proceedings.neurips.cc/paper_files/paper/2022/hash/4a36c3c51af11ed9f34615b81edb5bbc-Abstract-Conference.html) · [MACE-MPA-0 medium model](https://mace-docs.readthedocs.io/en/latest/guide/foundation_models.html)

<picture>
  <source media="(max-width: 767px)" srcset="examples/showcase_visuals/mlip_workflow_stacked.svg">
  <img src="examples/showcase_visuals/mlip_workflow.svg" alt="A 360-atom GaN parent seeds two defect arrangements. Pretrained MACE estimates energy and forces from atom types and positions. The analysis begins with supplied energies and finds that the balanced gap changes sign across batches.">
</picture>

[Wide workflow figure](examples/showcase_visuals/mlip_workflow.svg) · [Stacked workflow figure](examples/showcase_visuals/mlip_workflow_stacked.svg) · [Figure sources and reproduction](docs/mlip-workflow-figure.md)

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

The workflow subtracts GaN and Mg₃N₂ reference energies. At the same nominal `k`, V<sub>N</sub> and Mg<sub>i</sub> differ by `k` GaN formula units. The atom-balanced gap equals the raw normalized gap plus `k × E_GaN`, with `E_GaN` in eV per formula unit.

For `S` equally sampled configurations, the normalized free energy is `F_norm = F_sum + k_B T ln(S)`, where `F_sum` is the Boltzmann log-sum over their energies. The weight effective sample size (ESS) measures how concentrated those weights are. [Figure methods and data availability](docs/research-figures.md) · [Raw-energy reproduction guide](docs/showcase-raw-energy.md)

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

*The hexagonal wurtzite cell is transformed to an orthorhombic cell and repeated 5 × 3 × 3 to give the Ga₁₈₀N₁₈₀ parent.*

The [archived comparison](examples/showcase_visuals/defect_mechanisms.png) shows the full cells and 5 Å neighborhoods around selected Mg sites. Its recipe schematic has no site assignments in the archived structures. [Open the archived vacancy view](examples/showcase_visuals/crystal_hero.png).

## Citation and release scope

Cite the [software](CITATION.cff) by version and commit and the original research sources recorded with the data. Credit the MACE method and MACE-MPA-0 medium model. The [release scope and notices](docs/release-scope.md) describe the [MIT-licensed software and documentation](LICENSE), representative research assets and third-party terms.

## Using this work?

Cite the software or dataset using the citation information above. Use [GitHub Issues](https://github.com/heyyuxi/mg-doped-gan-ml-modelling/issues) for reproducibility reports, methodology questions, or proposed improvements.
