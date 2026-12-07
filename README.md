<a name="machine-learning-based-atomistic-modelling-of-mg-doped-gan"></a>

# Mg-Doped GaN: Atomistic Modelling with MACE

**[Explore the live research site](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/)** · [Quickstart](#try-the-analysis) · [Methods](#methods) · [Release](https://github.com/heyyuxi/mg-doped-gan-ml-modelling/releases/tag/v0.1.0)

**36,000** energy records · **360** parent atoms · **2** compensation mechanisms

[![Archived Mg-doped GaN supercell with orange Mg atoms, tan Ga atoms and blue N atoms](examples/showcase_visuals/readme_crystal_banner.png)](examples/showcase_visuals/crystal_hero.png)

*Archived Batch 3 initial nitrogen-vacancy structure at nominal loading `k = 4`, with 12 Mg, 168 Ga and 176 N atoms.*

Substitutional Mg is an acceptor in gallium nitride. Nitrogen vacancies (V<sub>N</sub>) and interstitial Mg (Mg<sub>i</sub>) can compensate the holes it supplies. The comparison accounts for GaN exchange because the two mechanisms change the composition differently.

## The sampled gap changes sign across batches

At nominal `k = 4` and 298.15 K, the atom-balanced gap `F_norm(VN) − F_norm(Mgi)` is measured in eV/cell.

**Batch 1** +0.7204 · **Batch 2** +0.7559 · **Batch 3** −0.3243 · **Pooled** −0.1543

Positive gaps favor Mg<sub>i</sub> and negative gaps favor V<sub>N</sub> in the sampled comparison. The sign reversal and [weight effective sample sizes near 1–2](examples/research_results/figure2_k4_sensitivity_ESS.png) point to **no robust preference**.

[![Balanced gap across six nominal Mg loadings at 298.15 K, with Batch 1 and Batch 2 above zero and Batch 3 and Pooled below zero at k = 4](examples/interactive/accepted_gap_explorer.png)](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results)

[Explore the interactive results](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#results) · [Offline explorer](examples/interactive/accepted_gap_explorer.html) · [Interactive guide](examples/interactive/usage.md)

## Where machine learning fits

This project grew out of my MSc research in Materials and Molecular Modelling at University College London (UCL). I generated configurations, ran MACE-based calculations on high-performance computing systems and later built the workflow for analysing the supplied energies.

The original modelling used pretrained MACE, a machine-learned interatomic potential that estimates total energies and atomic forces from species and positions. The current package starts from supplied total energies. [MACE method paper](https://proceedings.neurips.cc/paper_files/paper/2022/hash/4a36c3c51af11ed9f34615b81edb5bbc-Abstract-Conference.html) · [MACE-MPA-0 medium model](https://mace-docs.readthedocs.io/en/latest/guide/foundation_models.html)

[![Workflow from the GaN parent and Mg environments through pretrained MACE energies and forces to the supplied-energy comparison and its batch-dependent gap](examples/showcase_visuals/mlip_workflow.svg)](examples/showcase_visuals/mlip_workflow.svg)

[Open the full workflow figure](examples/showcase_visuals/mlip_workflow.svg) · [Figure sources and reproduction](docs/mlip-workflow-figure.md)

## Crystal and defect structures

[Explore the archived structures in 3D](https://heyyuxi.github.io/mg-doped-gan-ml-modelling/#structures)

[![Hexagonal wurtzite GaN cell, orthorhombic cell and 360-atom parent supercell with repeat subdivisions](examples/showcase_visuals/crystal_construction.png)](examples/showcase_visuals/crystal_construction.png)

*The hexagonal wurtzite cell is transformed to an orthorhombic cell and repeated 5 × 3 × 3 to give the Ga₁₈₀N₁₈₀ parent.*

[![Archived nitrogen-vacancy and Mg-interstitial cells, each with a magnified Mg neighborhood and a defect recipe schematic](examples/showcase_visuals/defect_mechanisms.png)](examples/showcase_visuals/defect_mechanisms.png)

*The Batch 3 initial structures at `k = 4` show the full cells and 5 Å neighborhoods around selected Mg sites. The schematic shows the two recipes. Its symbols have no site assignments in the archived structures.*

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

If you find this work useful in your own research, please consider citing the software or dataset using the citation information provided.

I'd love to hear how this work is being used, whether in academic research, industrial R&D, or other applications. If you're working on a similar problem, have questions about the methodology, or have found something that could be improved, please feel free to get in touch.
