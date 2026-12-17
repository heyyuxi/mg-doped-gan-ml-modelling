# Research figures: methods and interpretation

The figures in `examples/research_results/` summarize the supplied total-energy records. Their plotted values are also provided as CSV source tables. Regenerate them with `scripts/plot_research_results.py` by supplying the dataset manifest, aggregate replay directory, and output directory. The script reads the manifest and aggregate tables; it does not recalculate energies or run model inference.

## Notation

V<sub>N</sub> denotes a nitrogen vacancy, Mg<sub>i</sub> an interstitial Mg atom, and Mg<sub>Ga</sub> a Mg atom on a Ga site. The two mechanism labels identify construction recipes. F<sub>norm</sub> denotes the finite-sample normalized free energy. Chemical formulas use subscripts for atom counts, as in Ga<sub>180</sub>N<sub>180</sub>. Machine-readable mechanism IDs, column names, and archive names retain their original spelling.

## What the figures show

The balanced mechanism gap is F<sub>norm</sub>(V<sub>N</sub>) − F<sub>norm</sub>(Mg<sub>i</sub>) after the GaN reservoir correction. Negative values favor V<sub>N</sub> in the sampled comparison. Positive values favor Mg<sub>i</sub>. Nominal Mg is `100 * Mg_atoms / 180`, where the 180 denominator is the number of parent cation sites in Ga<sub>180</sub>N<sub>180</sub>. The parent cell contains 360 atoms. Actual cation Mg is `100 * Mg_atoms / (Ga_atoms + Mg_atoms)`, calculated from each structure's composition.

Figure 1A plots the balanced gap in eV/Mg at 298.15 K. Figure 1B compares raw and GaN-balanced gaps in eV/cell at `k = 4` and 298.15 K. Figure 1C plots the two Mg fractions in percent.

At `k = 4` and 298.15 K, the gaps are +0.7204 eV/cell (Batch 1), +0.7559 eV/cell (Batch 2), −0.3243 eV/cell (Batch 3) and −0.1543 eV/cell (Pooled). The sign changes across batches, so the Pooled summary does not establish a robust mechanism preference. Effective sample sizes (ESS) around 1–2 indicate concentrated Boltzmann weights in these finite samples.

The temperature figure plots the balanced mechanism gap for `k = 4` at five analysis temperatures using `source_k4_cohort_sensitivity.csv`. It shows how the finite-sample gap varies for Batch 1, Batch 2, Batch 3 and Pooled.

## Energy lineage and limits

Batch 1, Batch 2 and Batch 3 map to the unchanged source IDs `July1`, `July2` and `July3`. Pooled combines the three batches. The analysis contains 36,000 energy records, 12,000 per batch across six nominal loadings and both mechanisms. These totals count ledger records.

Batch 1 energies are historical values with unresolved convergence and checkpoint lineage. Batch 2 and Batch 3 energies are MACE-MPA-0 medium single points evaluated on archived relaxed geometries. The structure inventory contains 69,002 CIF files, with 2,998 expected Batch 1 relaxed CIFs unavailable. The full energy ledger, references, CIF archive and model checkpoint are held separately. These finite-sample summaries do not establish convergence, equilibrium, physical entropy, charged-defect thermodynamics, independent sampling or predictive performance.

## Regeneration

After a raw-energy replay, run:

```bash
python scripts/plot_research_results.py --dataset-dir /path/to/dataset --source-dir /path/to/replay-output --output-dir /path/to/figure-output
```

The dataset directory must include `dataset_manifest.csv` and the replay output must include `mechanism_gaps.csv` and `ensemble_metrics.csv`. The script writes four source CSV tables and three PNG/PDF figure pairs. All paths are supplied by the caller.

The [crystal renderer](../scripts/render_showcase_crystals.py) uses ASE and Matplotlib. Pass the archived wurtzite parent to `--parent-cif` and the Batch 3 initial `k = 4`, sample 1000 CIFs to `--vn-cif` and `--mgi-cif`. The script verifies the three input hashes before writing the images to `--output-dir`. The hero projects the complete vacancy-mechanism CIF. The defect comparison projects each full CIF with its cell frame and parent-reference subdivisions, and magnifies the original CIF atom centers within 5 Å of the Mg atom nearest the cell center. The recipe schematic illustrates one unit of each construction rule. Its symbols carry no site assignments in the archived structures.

The [MACE workflow figure](mlip-workflow-figure.md) uses accepted geometry and four sampled gap values. Its standard-library renderer generates both wide and stacked SVGs from local inputs.

## Attribution

Cite the software by title, version and commit, and cite the structure and energy sources recorded with the data. Credit the [MACE method](https://proceedings.neurips.cc/paper_files/paper/2022/hash/4a36c3c51af11ed9f34615b81edb5bbc-Abstract-Conference.html) and [MACE-MPA-0 medium model](https://mace-docs.readthedocs.io/en/latest/guide/foundation_models.html) for Batch 2 and Batch 3 single-point calculations. See the [release scope and notices](release-scope.md) for terms and structure source attribution.
