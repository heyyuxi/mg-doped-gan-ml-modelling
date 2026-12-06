# Machine Learning-Based Atomistic Modelling of Mg-Doped GaN

This project grew out of my MSc research in Materials and Molecular Modelling at University College London (UCL). I wanted to understand how different Mg compensation mechanisms in gallium nitride (GaN) compete with one another, using machine-learned interatomic potentials and statistical thermodynamics.

My research involved generating thousands of atomic configurations, running MACE-based calculations on high-performance computing systems, and analysing the resulting energy distributions.

After finishing my MSc, I revisited my original research and built a more reproducible analysis workflow. I'm sharing the code and research results here in the hope that they will be useful to others working on similar problems.

The repository contains an analysis-only Python workflow for processing total energies, exact compositions, finite-sample thermodynamics, and figures. It does not run MACE, relax structures, load model checkpoints, or require a GPU.

## Research summary

For each structure, the workflow subtracts GaN and Mg3N2 reference energies and accounts for the GaN reservoir exchange between Mgi and VN compositions. It then computes finite-sample normalized free energies, signed mechanism gaps, and effective sample size (ESS) from Boltzmann weights. Energy is reported in eV per simulation cell; temperature is in K.

At nominal loading `k = 4` and 298.15 K, the balanced gap `F_norm(VN) - F_norm(Mgi)` is +0.7204 eV/cell for July1, +0.7559 eV/cell for July2, and -0.3243 eV/cell for July3. The pooled gap is -0.1543 eV/cell. Positive values favor Mgi in this sampled comparison and negative values favor VN. The sign changes among cohorts, so the pooled value does not establish a robust mechanism preference. ESS values near 1-2 show that Boltzmann weight is concentrated in a small part of these finite samples; ESS is not an independent sample count.

![Reservoir-corrected mechanism gap and Mg composition](examples/research_results/figure1_balancing_composition.png)

*Figure 1. Balanced mechanism gap and Mg composition. Nominal Mg is measured against 180 parent cation sites; actual cation Mg is Mg/(Ga+Mg). The pristine parent cell Ga180N180 contains 360 atoms and 180 cation sites.*

![Cohort sensitivity and effective sample size at k=4](examples/research_results/figure2_k4_sensitivity_ESS.png)

*Figure 2. Cohort-specific and pooled comparisons at k=4 and 298.15 K, with ESS for the finite sampled ensembles.*

The adjacent CSV files provide the plotted values. The full 36,000-row energy ledger, reference records, and structure files are not included in this source distribution. The inventory used in the analysis contains 69,002 CIF files; 2,998 expected July1 relaxed structures were unavailable. Source-table and figure files in this repository summarize the analysis, but do not replace those underlying records.

## Energy and model provenance

The 36,000 energy records comprise 12,000 records from each of three cohorts, across 36 groups, six nominal loadings, two mechanisms, and five historical temperatures. July1 contains historical energies for archived relaxed structures; its convergence and checkpoint lineage are unknown. July2 and July3 contain MACE-MPA-0 medium single-point energies evaluated on archived relaxed geometries. These are single-point calculations, not new relaxations. The checkpoint source and SHA-256 recorded with the research data identify the model artifact; the checkpoint itself is not included here. MACE-MPA-0 is distributed by the [MACE project](https://github.com/ACEsuit/mace#pretrained-foundation-models).

I developed the downstream analysis to make atom counting, reference subtraction, reservoir terms, sampling measure, and cohort sensitivity explicit. The original single-point calculations and the analysis software are distinct parts of the work: this repository reproduces analysis from supplied records and does not perform those calculations.

## Synthetic quickstart

Python 3.10 or newer is required. From the repository root, create an environment and install the package with its plotting extra.

**macOS/Linux**

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install ".[plot]"
ganmg showcase raw-synthetic --outdir showcase-synthetic
```

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install ".[plot]"
ganmg showcase raw-synthetic --outdir showcase-synthetic
```

The quickstart generates invented teaching data. It does not access research records, a model, or a GPU. You can also replay the checked-in synthetic CSV inputs through the general raw-energy command:

```bash
ganmg showcase raw --input examples/raw_energy_showcase/synthetic_raw_energies.csv --references examples/raw_energy_showcase/synthetic_references.csv --outdir showcase-replay
```

## Reproduce an analysis from raw energies

For a compatible ledger and reference file available to you, the raw-energy command validates inputs, derives atom-balanced mixing energies, computes finite-sample summaries, and writes tables, figures, and an input-hash manifest. It does not require CIF files or run model inference.

```bash
DATASET=/path/to/your/dataset
OUT=./analysis-output
python -m gan_mg.cli showcase raw \
  --input "$DATASET/raw_energies.csv" \
  --references "$DATASET/references.csv" \
  --outdir "$OUT" \
  --chronological-cohort July1 \
  --chronological-cohort July2 \
  --chronological-cohort July3
```

On Windows PowerShell:

```powershell
$dataset = 'C:\path\to\your\dataset'
$out = '.\analysis-output'
python -m gan_mg.cli showcase raw --input "$dataset\raw_energies.csv" --references "$dataset\references.csv" --outdir $out --chronological-cohort July1 --chronological-cohort July2 --chronological-cohort July3
```
The command writes `mixing_energies.csv`, `ensemble_metrics.csv`, `mechanism_gaps.csv`, `group_sensitivity.csv`, `gap_sensitivity.csv`, three PNG figures, and a manifest. The manifest records input hashes and interpretation limits. Hashes identify bytes; they do not establish provenance or redistribution rights. See [the raw-energy input and output definitions](docs/showcase-raw-energy.md).

To regenerate the research figures and their source tables from a dataset manifest and aggregate replay output:

```bash
python scripts/plot_research_results.py \
  --dataset-dir /path/to/dataset \
  --source-dir /path/to/analysis-output \
  --output-dir ./research-figures
```

The dataset directory must contain `dataset_manifest.csv`; the replay directory must contain `mechanism_gaps.csv` and `ensemble_metrics.csv`. The script reads those tables and writes four CSV source tables and two PNG/PDF figure pairs. It does not recalculate energies or run inference. See [figure methods and interpretation](docs/research-figures.md).

## Interpretation and citation

These are finite-sample summaries of the supplied eligible records. Mgi and VN structures at the same nominal loading have different exact compositions; the comparison includes the stated GaN reservoir correction. ESS describes weight concentration, not independent sampling. The cohort-dependent sign change limits interpretation of the pooled comparison. The analysis does not establish convergence, equilibrium, physical entropy, charged-defect thermodynamics, independent sampling, or predictive performance.

For scholarly use, cite the software by title, version, and commit, and cite the original structure and energy sources identified in the accompanying data records. Credit the MACE project and identify the MACE-MPA-0 medium model for July2/July3 single-point calculations. The source distribution is under the MIT License; that license applies to the software and does not grant rights to data or third-party materials. Check source terms and attribution requirements before reusing data or derived results.

## Software

The distribution is `mg-doped-gan-ml-modelling`; the Python import is `gan_mg` and the command-line entry point is `ganmg`. The package supports analysis of supplied records; live inference and structure relaxation are outside its current scope.

## Using this work?

If you find this work useful in your own research, please consider citing the software or dataset using the citation information provided.

I'd love to hear how this work is being used, whether in academic research, industrial R&D, or other applications. If you're working on a similar problem, have questions about the methodology, or have found something that could be improved, please feel free to get in touch.
