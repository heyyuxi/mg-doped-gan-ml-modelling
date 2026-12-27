# Research page

The [static research page](index.html) brings together archived crystal views, the two compensation mechanisms, and the sampled energy results. Its [MACE workflow figure](../docs/mlip-workflow-figure.md) traces the original energy and force calculations and the downstream analysis of the supplied energy records. The repository [quickstart](../README.md#try-the-analysis) and [executed notebook](../examples/notebooks/synthetic_raw_energy.ipynb) use synthetic teaching data.

## Viewport-first interaction

Chapter links prioritize a complete primary working view on ordinary desktop viewports: the crystal and its controls, the workflow figure, or the evidence chart. Detailed figures, provenance and extended analysis remain below for deliberate exploration. On narrow screens, short windows and enlarged text, content may flow naturally instead of being clipped. Hero rotation uses consistent camera-orbit directions across both drag axes and momentum.

## Preview locally

From the repository root, use Python 3.10 or newer. Choose a new or empty output directory. The project-subpath preview uses no additional packages or network assets.

```bash
python scripts/stage_research_page.py --output .local-verification/pages-preview/gan-research
python -m http.server 8765 --bind 127.0.0.1 --directory .local-verification/pages-preview
```

Open <http://127.0.0.1:8765/gan-research/>. In **Structures**, select a parent stage or an archived CIF. Drag directly to rotate on mouse or touchscreen; use the wheel or two-finger pinch to zoom. Swipes outside the crystal continue to scroll the page. Focus the crystal and use arrow keys, plus/minus, or Home to rotate, zoom, or reset. Reset view and the scientific cell overlays remain available. Static figures are available if WebGL is unavailable. The [interactive usage guide](../examples/interactive/usage.md) explains how to open the same six relaxed structures with a local Chemiscope installation.

In **Results**, the static loading plot is available immediately and the chart loads as you approach the section. Use **Temperature** to compare five temperatures at nominal *k* = 4. The checkboxes control Batch 1, Batch 2, Batch 3 and Pooled. Open **Released point details** for the loading and temperature series, including the raw gap, GaN correction and balanced gap per Mg. Weight effective sample size and record counts are available at *k* = 4 and 298.15 K. The [standalone explorer](../examples/interactive/accepted_gap_explorer.html) and [static loading plot](../examples/interactive/accepted_gap_explorer.png) also open locally. The source IDs remain `July1`, `July2` and `July3`.

## Rebuild the 3D payload with local inputs

Run the builder in the ASE, NumPy and Matplotlib environment used by the crystal renderer. Supply the read-only accepted GaN parent and the two archived Batch 3 sample 1000 initial CIFs. The paths below are placeholders for those files.

```bash
python scripts/build_crystal_viewer_data.py --parent-cif PATH_TO_PARENT --vn-cif PATH_TO_INITIAL_VN --mgi-cif PATH_TO_INITIAL_MGI --output crystal-views.json
```

The builder checks the three CIF hashes and the accepted six-structure Chemiscope dataset hash. It copies the atom centers and cell vectors from these structures, derives the two parent stages using the documented integer basis matrices, and writes the face segments at the parent repeat fractions. The embedded view applies those fractions to the displayed CIF vectors for the doped structures. The payload is limited to eleven views and includes source identifiers, input hashes and the existing ledger energy roles for the six relaxed views. Keep the original CIFs local. The [release scope](../docs/release-scope.md) covers the representative payload and its provenance.

## Viewer distribution

The page uses the official [3Dmol.js 2.5.5 npm distribution](https://www.npmjs.com/package/3dmol/v/2.5.5) and the [3Dmol.js API](https://3dmol.csb.pitt.edu/doc/). Please cite Nicholas Rego and David Koes, “3Dmol.js: molecular visualization with WebGL,” *Bioinformatics* 31(8), 1322–1324 (2015). [DOI](https://doi.org/10.1093/bioinformatics/btu829).

The vendored files below are copied byte-for-byte from the official tarball (SHA-256 `26d91c5036d4efe78fc032c22cb692fea92bbb3cb1e65d20bf3869673fb3d8f5`). The [upstream BSD-3-Clause license](vendor/3Dmol-LICENSE.txt) carries the incorporated GLmol, Three.js and jQuery credits and license text. The [bundle notice](vendor/3Dmol-min.js.LICENSE.txt) identifies the distributed build.

| Upstream file | SHA-256 |
| --- | --- |
| `build/3Dmol-min.js` | `f7cc78921ae72e7623e89cdd111434f58c2efddd2ffda1cd212644b406fb8016` |
| `LICENSE` | `4c6eaaed856f3f28a3b1a98e74f4a8a71618de7d51ea4155c29f6f793bcef861` |
| `build/3Dmol-min.js.LICENSE.txt` | `ae3bfc688d0c9687b76e0ecc7fece0b393bcb4acf2aee09e19dda697eaa10b16` |

The offline explorer includes the official [Plotly.js 3.0.1 distribution](https://www.npmjs.com/package/plotly.js-dist-min/v/3.0.1) (bundle SHA-256 `a32e817bb121e9e89016ce4cee85ee3f1c66f6a6c95c4b53a5f488f77756d7a4`), its [MIT license](vendor/Plotly-LICENSE.txt) and [component notices](vendor/Plotly-THIRD-PARTY-NOTICES.txt). Staging copies the offline explorer byte for byte, generates the themed chart and point tables from the released source records, and extracts the verified Plotly bundle as a separate asset for the themed chart.

## Stage for reviewed hosting

Hosting requires separate owner approval for the exact staged assets. Stage a fresh output directory with `--repository-url` set to the intended GitHub repository URL and `--ref` set to the reviewed commit SHA. This retains relative page assets and routes repository links to that repository and its reviewed files. Review the staged directory and use its contents, including `.nojekyll`, as the root of the approved Pages source. The project-subpath preview command above tests this layout. Use a verified Pages URL for the repository link after approved hosting is complete.
