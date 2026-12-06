# Machine Learning-Based Atomistic Modelling of Mg-Doped GaN

**Why can compensation offset Mg doping in gallium nitride (GaN)?** Mg on a Ga site acts as an acceptor. Nitrogen vacancies and Mg interstitials can compensate the holes it is meant to supply. The original modelling used pretrained MACE to estimate configuration energies and forces. This repository compares the two mechanisms using 36,000 supplied energy records from configurations built on a 360-atom GaN parent (12,000 each in Batch 1, Batch 2 and Batch 3). It reproduces the downstream atom-balanced gaps, batch sensitivity and figures.

<p align="center">
  <img src="examples/showcase_visuals/crystal_hero.png" width="380" alt="Archived Mg-doped GaN supercell with orange Mg atoms, tan Ga atoms and blue N atoms">
</p>

*Archived Batch 3 initial nitrogen-vacancy structure at nominal loading `k = 4`, with 12 Mg, 168 Ga and 176 N atoms.*

This project grew out of my MSc research in Materials and Molecular Modelling at University College London (UCL). I generated configurations, ran MACE-based calculations on high-performance computing systems and later built the reproducible workflow for analysing the supplied energies.

- [Research page and local preview](research/README.md) for the structures, interactive figure, provenance and interpretation.
- [Figure methods and data availability](docs/research-figures.md) and [raw-energy reproduction guide](docs/showcase-raw-energy.md).
- [Executed synthetic notebook](examples/notebooks/synthetic_raw_energy.ipynb), [offline results explorer](examples/interactive/accepted_gap_explorer.html) and [interactive guide](examples/interactive/usage.md).

## Try the analysis

Install the plotting extra in a Python 3.10+ virtual environment and run the quickstart with invented teaching data.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\Activate.ps1
python -m pip install ".[plot]"
ganmg showcase raw-synthetic --outdir showcase-synthetic
```

Cite the [software](CITATION.cff) and the original research sources recorded with the data, and credit the MACE project. The [release scope and notices](docs/release-scope.md) describe the MIT-licensed software and documentation, representative research assets and third-party terms.

## Using this work?

If you find this work useful in your own research, please consider citing the software or dataset using the citation information provided.

I'd love to hear how this work is being used, whether in academic research, industrial R&D, or other applications. If you're working on a similar problem, have questions about the methodology, or have found something that could be improved, please feel free to get in touch.
