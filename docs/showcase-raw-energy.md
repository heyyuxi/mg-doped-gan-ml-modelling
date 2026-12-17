# Raw total-energy Showcase v1

`ganmg showcase raw` is the portable analysis entrypoint. It reads raw total
energies and exact atom counts, subtracts the supplied GaN and Mg<sub>3</sub>N<sub>2</sub> references,
calculates sampled finite-temperature statistics, and makes plots from those
calculated results. It never consumes precomputed mixing energies or summary
tables.

## Quickstart

```bash
ganmg showcase raw-synthetic --outdir showcase-synthetic
ganmg showcase raw --input examples/raw_energy_showcase/synthetic_raw_energies.csv --references examples/raw_energy_showcase/synthetic_references.csv --outdir showcase-replay
```

Install with the plotting extra using the [README quickstart](../README.md).
Both commands use the same raw analysis and plotting function.
The inputs, tables, and figures in `examples/raw_energy_showcase/` use invented energies.
Raw results are
written as `mixing_energies.csv`, `ensemble_metrics.csv`, `mechanism_gaps.csv`,
`group_sensitivity.csv`, `gap_sensitivity.csv`, three PNG figures, and a
manifest containing input hashes and interpretation limits.

## Input contract

The raw energy CSV has an exact ordered header:

```text
schema_version,structure_id,cohort,mechanism,k_nominal,sample,Ga_atoms,Mg_atoms,N_atoms,total_energy_eV_cell,energy_role,eligibility,source_sha256,cif_sha256,reference_id,reference_sha256,protocol_id
```

Version 1 requires a unique structure ID and unique `(cohort, mechanism, k,
sample)` key, at least two cohorts, both mechanisms at every nominal loading in each cohort,
finite total energies, lowercase SHA-256 source/reference
identities, and `eligibility=sampled_replay_accepted`. `energy_role` is either
`single_point_energy` or `archived_relaxed_energy`. Archived historical energy
rows support sampled replay only. The input status identifies upstream
admission for this scoped analysis. Physical convergence requires separate evidence.

Reserved cohort names are `pooled`, `top1`, `top5`, `top10` and any name
starting with `without_`. They would collide with derived ensembles or weight columns.
For three cohorts with a known chronological order, repeat
`--chronological-cohort` three times in that order to include cumulative
comparisons in the sensitivity tables. Temperatures must be positive and unique.

Composition is enforced exactly for the parent cell. Mg<sub>i</sub> has
Ga = 180 − 2*k*, Mg = 3*k*, N = 180. V<sub>N</sub> has Ga = 180 − 3*k*, Mg = 3*k*, N = 180 − *k*. The shared
reference CSV has exactly one row and the ordered columns:

```text
reference_id,reference_sha256,GaN_eV_per_FU,Mg3N2_eV_per_FU,protocol_id
```

Every raw row must name that same reference and protocol. Energies are in
eV/cell; reference energies are in eV per formula unit (FU). Mixing energy is
E<sub>total</sub> − N<sub>Ga</sub> E<sub>GaN</sub> − (N<sub>Mg</sub>/3) E<sub>Mg₃N₂</sub>.

## Composition and interpretation

Nominal Mg doping percent is `100 * Mg_atoms / 180`, the parent/site denominator
used to define nominal k. The actual cation fraction `100 * Mg/(Ga+Mg)` is
reported separately in `mixing_energies.csv`. At the same nominal *k*, Mg<sub>i</sub> and V<sub>N</sub> have distinct exact
compositions. Balanced mechanism gaps account for exchanging k GaN formula
units with the reservoir. The sign convention is F<sub>norm</sub>(V<sub>N</sub>) − F<sub>norm</sub>(Mg<sub>i</sub>),
so negative values favor V<sub>N</sub> in the sampled comparison.

For a finite set of *S* equally sampled states, F<sub>sum</sub> = −k<sub>B</sub> *T* ln(∑ exp(−*E*/(k<sub>B</sub> *T*)))
and F<sub>norm</sub> = F<sub>sum</sub> + k<sub>B</sub> *T* ln(*S*). F<sub>norm</sub> is the finite-sample normalized free
energy in eV/cell. ESS is the inverse sum of squared normalized state weights;
it describes weight concentration and is not an independent sample count.
Neither entropy nor equilibrium is inferred from these finite samples.

## Output figures

* `pooled_fnorm_vs_nominal_mg.png`: Mg<sub>i</sub> and V<sub>N</sub> panels with multi-temperature
  curves against nominal Mg percent.
* `pooled_signed_gap_vs_nominal_mg.png`: balanced signed gap against nominal
  Mg percent across temperatures.
* `pooled_cohort_sensitivity.png`: pooled-minus-leave-one-cohort-out gap shifts.

The points are finite-sample summaries of the supplied eligible rows. They do
not imply convergence or generalization beyond those rows.
