# Local interactive examples

## Balanced gaps by loading and temperature

Open the [offline results explorer](accepted_gap_explorer.html) from disk. Select loading or temperature, toggle Batch 1, Batch 2, Batch 3 and Pooled independently, and hover or tap a point to inspect its gap. The [static loading preview](accepted_gap_explorer.png) and the [legacy temperature figure](k4_cohort_gap.html) with its [static preview](k4_cohort_gap.png) use the accepted aggregate CSVs. Source tables retain `July1`, `July2` and `July3` as batch IDs.

From the repository root, run the generators in a local Python environment with Plotly 6.2.0 and Matplotlib 3.10.5 to reproduce the checked-in HTML exports and PNG previews. Each script reads the checked-in source tables and writes an HTML file and a PNG. Use `--output-dir` to write a separate copy.

```bash
python scripts/render_accepted_gap_explorer.py
python scripts/render_showcase_interactive.py
```

## Illustrative relaxed structures at k = 4

A local notebook with Chemiscope installed can open the structure-only view from the repository root. Use the [six-structure dataset](k4_relaxed_structures.chemiscope.json.gz).

```python
import chemiscope

chemiscope.show_input("examples/interactive/k4_relaxed_structures.chemiscope.json.gz", mode="structure")
```

For a browser-only session, first save a copy of the [standalone Chemiscope viewer](https://chemiscope.org/chemiscope_standalone.html). Open that copy from disk in an offline browser and use its **Load/Save** menu to load the six-structure dataset locally. The standalone viewer requests optional icon fonts from a CDN when online. The research page embeds the same six geometries in its local 3Dmol.js viewer.

The viewer uses the lowest available sample index within each of the six batch and mechanism combinations, regardless of energy. Each geometry comes from a relaxed CIF whose hash matches its linked energy record. The accepted ledger has 33,002 relaxed-geometry metadata matches and 2,998 missing Batch 1 relaxed geometries. All six illustrated records have matched relaxed geometries.

Batch 1 entries have historical `archived_relaxed_energy` values with unresolved convergence and checkpoint lineage. Batch 2 and Batch 3 entries have `single_point_energy` values from the MACE-MPA-0 medium model on archived relaxed CIFs. The property panel shows the ledger total energy in eV per cell and retains the source batch IDs as provenance fields. The archived mechanism categories are labeled `VN` for V<sub>N</sub> and `Mgi` for Mg<sub>i</sub>. These cells differ in composition and energy lineage. The viewer illustrates geometry and record provenance without comparing mechanism thermodynamics.

To regenerate the compressed dataset as well as the Plotly figure and PNG, use an opt-in local environment with ASE 3.25.0 and Chemiscope 1.1.0 in addition to the plotting tools. Point `--dataset-dir` to the accessible, read-only accepted dataset containing `dataset_manifest.csv`, `raw_energies.csv` and `structures/relaxed/`.

```bash
python scripts/render_showcase_interactive.py --dataset-dir /path/to/accepted/dataset
```

Keep the raw dataset, original CIFs and any additional regeneration outputs local. See the [release scope](../../docs/release-scope.md) for the representative files included in V1.
