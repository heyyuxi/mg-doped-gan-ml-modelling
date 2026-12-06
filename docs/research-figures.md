# Research figures: methods and interpretation

The figures in `examples/research_results/` summarize the supplied total-energy records. Their plotted values are also provided as CSV source tables. Regenerate them with `scripts/plot_research_results.py` by supplying the dataset manifest, aggregate replay directory, and output directory. The script reads the manifest and aggregate tables; it does not recalculate energies or run model inference.

## What the figures show

The balanced mechanism gap is `F_norm(VN) - F_norm(Mgi)` after the GaN reservoir correction. Negative values favor VN in the sampled comparison; positive values favor Mgi. Nominal Mg is `100 * Mg_atoms / 180`, where the 180 denominator is the number of parent cation sites in Ga180N180. The parent cell contains 360 atoms. Actual cation Mg is `100 * Mg_atoms / (Ga_atoms + Mg_atoms)`, calculated from each structure's composition.

At `k = 4` and 298.15 K, the cohort-specific gaps are +0.7204 eV/cell (July1), +0.7559 eV/cell (July2), and -0.3243 eV/cell (July3); the pooled gap is -0.1543 eV/cell. The sign changes across cohorts, so the pooled summary does not establish a robust mechanism preference. ESS values around 1-2 indicate concentrated Boltzmann weights in these finite samples; ESS is not an independent sample count.

## Energy lineage and limits

The analysis contains 36,000 energy records: 12,000 per cohort across six nominal loadings and both mechanisms. July1 energies are historical values for archived relaxed structures; convergence and checkpoint lineage are unknown. July2 and July3 energies are MACE-MPA-0 medium single points on archived relaxed geometries, not newly relaxed structures. The checkpoint is not included in this software distribution.

The structure inventory contains 69,002 CIF files, with 2,998 expected July1 relaxed CIFs unavailable. The full energy ledger, references, and CIF archive are not included in this source distribution. These finite-sample summaries do not establish convergence, equilibrium, physical entropy, charged-defect thermodynamics, independent sampling, or predictive performance.

## Regeneration

After a raw-energy replay, run:

```bash
python scripts/plot_research_results.py --dataset-dir /path/to/dataset --source-dir /path/to/replay-output --output-dir /path/to/figure-output
```

The dataset directory must include `dataset_manifest.csv`; replay output must include `mechanism_gaps.csv` and `ensemble_metrics.csv`. The script writes four source CSV tables and two PNG/PDF figure pairs. All paths are supplied by the caller.

## Attribution

Cite the software by title, version, and commit. Cite structure and energy sources using the records supplied with the data, and acknowledge the MACE project and the MACE-MPA-0 medium model for July2/July3 single-point calculations. The software MIT license does not grant rights to data, structures, model files, or third-party materials; consult their source terms before reuse.
