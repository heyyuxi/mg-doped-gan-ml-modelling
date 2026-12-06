# Graphical abstract for Mg compensation in GaN

**Alt text**

A 360-atom GaN parent seeds the vacancy and interstitial configurations. A local Mg environment illustrates how pretrained MACE uses atomic species and positions to evaluate total energy and forces. The package starts from supplied total energies. After GaN reservoir balancing, the vacancy gap at k = 4 and 298.15 K is positive for Batch 1 and Batch 2 and negative for Batch 3 and the pooled records.

**Caption**

The 360-atom wurtzite GaN parent seeds the two Mg compensation recipes. The highlighted local Mg environment illustrates the geometric input to pretrained MACE and its total-energy and atomic-force outputs. Batch 2 and Batch 3 use MACE-MPA-0 medium single-point energies on archived relaxed geometries. Batch 1 energies are historical and have unknown convergence and checkpoint lineage. The package starts from supplied total energies and applies a GaN reservoir correction to compare the sampled mechanisms. The plot shows the balanced vacancy-minus-interstitial gap at k = 4 and 298.15 K. Negative values favor the vacancy mechanism in this comparison.

## Display and regeneration

Use [`mlip_workflow.svg`](../examples/showcase_visuals/mlip_workflow.svg) at wide display sizes and [`mlip_workflow_stacked.svg`](../examples/showcase_visuals/mlip_workflow_stacked.svg) when the image has roughly 850 CSS pixels or less available. With typical page gutters, a `<picture>` source at `max-width: 899px` is a starting point. Use `width: 100%; height: auto` and center the stacked image with `max-width: 520px` so it stays compact on tablets. Keep the caption as page text. The SVGs are self-contained vector exports for zoom or print. Each includes a title and a description with the plotted values.

From the repository root, run `python scripts/render_mlip_workflow.py`. The renderer uses the Python standard library and supports `--output-dir` for generating a comparison copy. It reads the existing evidence files and writes only the two figure layouts.

## Sources and attribution

- The panel art and layout are original to this project. The GaN parent and Mg-centered view are new orthographic projections of the accepted [`crystal-views.json`](../research/crystal-views.json) payload. The parent is the supercell derived from `GaN_MaterialsProject.cif` using the existing construction renderer. The local view uses archived relaxed CIF `July_2025_no_seed_batch_3/GaN_MgSub12_VN4_Sample1_20250725_163152`, SHA-256 `66d5ba9267ad967d74f6fd44eae57816e608b0f90c379d9ecb43698a33b175fa`. It displays atoms within 3.2 Å of the first Mg in source order including periodic images. The dotted rays highlight the projected environment. The neighborhood radius, rendered atom sizes and force arrow are illustration choices. See the [crystal payload builder](../scripts/build_crystal_viewer_data.py) and [research figure notes](research-figures.md) for geometry provenance and source terms.
- The right-hand plot reads the four k = 4 rows at 298.15 K in the accepted [balanced-gap source table](../examples/research_results/source_balanced_gap_298K.csv) and converts the balanced eV/Mg column to meV/Mg. Its points are +60.0, +63.0, −27.0 and −12.9 meV/Mg for Batch 1, Batch 2, Batch 3 and Pooled, respectively, rounded here to one decimal place. The renderer retains source IDs `July1`, `July2`, `July3` and `pooled` for lookup.
- Cite Ilyes Batatia, Dávid Péter Kovács, Gregor Simm, Christoph Ortner and Gábor Csányi, *MACE: Higher Order Equivariant Message Passing Neural Networks for Fast and Accurate Force Fields*, NeurIPS 2022, for the method. The MACE-MPA-0 medium name follows the official checkpoint documentation. [MACE paper](https://proceedings.neurips.cc/paper/2022/hash/4a36c3c51af11ed9f34615b81edb5bbc-Abstract-Conference.html), [MACE foundation model documentation](https://mace-docs.readthedocs.io/en/latest/guide/foundation_models.html).
