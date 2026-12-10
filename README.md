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

*The cover shows the [archived relaxed Mg-interstitial supercell](research/crystal-views.json) from Batch 2, sample 1, at nominal `k = 4`. Ga is tan, N is blue and Mg is copper. The inset shows atom centers within 4 Å of a selected Mg in the same structure, without bonds or site assignments. The radius is for illustration. The two defect recipes record construction counts.*

*In the original modelling, pretrained MACE estimated total energy `E` and atomic forces F<sub>i</sub> = −∇<sub>i</sub>E. The public analysis starts from supplied energies. At `k = 4` and 298.15 K, the signed composition-corrected normalized gap `F_norm(VN) − F_norm(Mgi)` is +0.7204, +0.7559 and −0.3243 eV/cell for Batches 1–3, and −0.1543 eV/cell when pooled. The mixed signs indicate no robust preference.*

**36,000** energy records · **360** parent atoms · **2** compensation mechanisms

Substitutional Mg is an acceptor in gallium nitride. Nitrogen vacancies (V<sub>N</sub>) and interstitial Mg (Mg<sub>i</sub>) can compensate the holes it supplies. The comparison accounts for GaN exchange because the two mechanisms change the composition differently.

The defect recipes are V<sub>N</sub> + 3 Mg<sub>Ga</sub> and Mg<sub>i</sub> + 2 Mg<sub>Ga</sub>, where Mg<sub>Ga</sub> denotes Mg on a Ga site. The notation records construction bookkeeping only.

## Batch 3 initial structures

[![Two archived initial supercells at the same orientation and scale, with cell outlines and Ga in tan, N in blue and Mg in orange.](examples/showcase_visuals/readme_initial_structures.svg)](examples/showcase_visuals/readme_initial_structures.svg)

Both initial geometries come from Batch 3, nominal `k = 4`, sample 1000, in archive `July_2025_no_seed_batch_3`. The matching views use the same camera and scale. Ga is tan, N is blue and Mg is orange.

**Nitrogen vacancy, Ga<sub>168</sub>Mg<sub>12</sub>N<sub>176</sub>**\
`GaN_MgSub12_VN4_Sample1000_20250725_163201`

**Mg interstitial, Ga<sub>172</sub>Mg<sub>12</sub>N<sub>180</sub>**\
`GaN_MgSub8_MgInt4_Sample1000_20250726_201742`

[Explore the archived structures in 3D](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#structures) · [Public coordinate source](research/crystal-views.json) · [README figure renderer](scripts/render_readme_visuals.py)

## The sampled gap changes sign across batches

At nominal `k = 4` and 298.15 K, the atom-balanced gap `F_norm(VN) − F_norm(Mgi)` is measured in eV/cell.

**Batch 1** +0.7204 · **Batch 2** +0.7559 · **Batch 3** −0.3243 · **Pooled** −0.1543

Positive gaps favor Mg<sub>i</sub> and negative gaps favor V<sub>N</sub> in the sampled comparison. The sign reversal and [weight effective sample sizes near 1–2](examples/research_results/figure2_k4_sensitivity_ESS.png) point to **no robust preference**.

[![Balanced gap across six nominal Mg loadings at 298.15 K, with Batch 1 and Batch 2 above zero and Batch 3 and Pooled below zero at k = 4](examples/interactive/accepted_gap_explorer.png)](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results)

[Explore the interactive results](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results) · [Offline explorer](examples/interactive/accepted_gap_explorer.html) · [Interactive guide](examples/interactive/usage.md)

## Where machine learning fits

The original research at University College London (UCL) generated atomistic configurations and used the pretrained MACE interatomic potential on high-performance computing systems to estimate total energies and atomic forces from atomic species and positions. The public analysis package starts from supplied total energies. [MACE method paper](https://proceedings.neurips.cc/paper_files/paper/2022/hash/4a36c3c51af11ed9f34615b81edb5bbc-Abstract-Conference.html) · [MACE-MPA-0 medium model](https://mace-docs.readthedocs.io/en/latest/guide/foundation_models.html)

[![Workflow from the GaN parent and Mg environments through pretrained MACE energies and forces to the supplied-energy comparison and its batch-dependent gap](examples/showcase_visuals/mlip_workflow.svg)](examples/showcase_visuals/mlip_workflow.svg)

[Open the full workflow figure](examples/showcase_visuals/mlip_workflow.svg) · [Figure sources and reproduction](docs/mlip-workflow-figure.md)

## Crystal and defect structures

[![Hexagonal wurtzite GaN cell, orthorhombic cell and 360-atom parent supercell with repeat subdivisions](examples/showcase_visuals/crystal_construction.png)](examples/showcase_visuals/crystal_construction.png)

*The hexagonal wurtzite cell is transformed to an orthorhombic cell and repeated 5 × 3 × 3 to give the Ga₁₈₀N₁₈₀ parent.*

The [archived comparison](examples/showcase_visuals/defect_mechanisms.png) shows the full cells and 5 Å neighborhoods around selected Mg sites. Its recipe schematic has no site assignments in the archived structures. [Open the archived vacancy view](examples/showcase_visuals/crystal_hero.png).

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
- The supplied ledger has **36,000 energy records**, with 12,000 per batch. Geometry and calculation lineage vary by batch. A research replay requires a compatible private ledger and reference energies. The full structure archive and model checkpoint are held separately.

These finite-sample comparisons do not establish equilibrium, physical entropy, charged-defect thermodynamics, convergence, independent sampling or predictive accuracy.

[Analysis implementation](src/gan_mg/raw_showcase.py) · [Tests](tests) · [CI workflow](.github/workflows/ci.yml) · [Research page and local preview](research/README.md)

## Citation and release scope

Cite the [software](CITATION.cff) by version and commit and the original research sources recorded with the data. Credit the MACE method and MACE-MPA-0 medium model. The [release scope and notices](docs/release-scope.md) describe the [MIT-licensed software and documentation](LICENSE), representative research assets and third-party terms.

## Using this work?

Cite the software or dataset using the citation information above. Use [GitHub Issues](https://github.com/heyyuxi/mg-doped-gan-ml-modelling/issues) for reproducibility reports, methodology questions, or proposed improvements.
