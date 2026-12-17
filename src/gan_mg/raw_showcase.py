"""Portable raw total-energy Showcase entrypoint (schema v1)."""
from __future__ import annotations

import argparse, csv, hashlib, json, math
from itertools import combinations
from pathlib import Path
from typing import Any

from gan_mg._mpl import BALANCED_GAP, F_NORM, VN_LABEL, ensure_agg, mechanism_label
from gan_mg.science.thermo_kernel import reference_subtracted_energy, summarize_sampled_energies

RAW = ("schema_version","structure_id","cohort","mechanism","k_nominal","sample","Ga_atoms","Mg_atoms","N_atoms",
       "total_energy_eV_cell","energy_role","eligibility","source_sha256","cif_sha256","reference_id","reference_sha256","protocol_id")
REF = ("reference_id","reference_sha256","GaN_eV_per_FU","Mg3N2_eV_per_FU","protocol_id")
TEMPS=(1.0,100.0,298.15,500.0,1000.0)
OUTPUT_NAMES = (
    "mixing_energies.csv", "ensemble_metrics.csv", "mechanism_gaps.csv",
    "group_sensitivity.csv", "gap_sensitivity.csv", "pooled_fnorm_vs_nominal_mg.png",
    "pooled_signed_gap_vs_nominal_mg.png", "pooled_cohort_sensitivity.png",
    "showcase_manifest.json",
)


def read_csv(path: Path, columns: tuple[str, ...]) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(columns):
            raise ValueError(f"CSV header mismatch (Showcase raw schema v1): {path.name}")
        rows = []
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"CSV column count mismatch at {path.name}:{reader.line_num}")
            rows.append(row)
        return rows

def is_sha256(value:str)->bool:
    return len(value)==64 and all(c in "0123456789abcdef" for c in value)

def digest(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1048576),b""): h.update(block)
    return h.hexdigest()

def read_inputs(raw_path: Path, ref_path: Path) -> tuple[list[dict[str,Any]],dict[str,Any]]:
    refs = read_csv(ref_path, REF)
    if len(refs)!=1: raise ValueError("reference CSV must contain exactly one row")
    ref=refs[0]
    if not ref["reference_id"].strip() or not ref["protocol_id"].strip() or not is_sha256(ref["reference_sha256"]): raise ValueError("invalid reference identity or digest")
    eg,em=float(ref["GaN_eV_per_FU"]),float(ref["Mg3N2_eV_per_FU"])
    if not math.isfinite(eg) or not math.isfinite(em): raise ValueError("reference energies must be finite")
    source = read_csv(raw_path, RAW)
    if not source: raise ValueError("raw CSV must contain rows")
    seen=set(); ids=set(); rows=[]
    for row in source:
        try:
            if int(row["schema_version"])!=1: raise ValueError("schema_version must equal 1")
            k,sample=int(row["k_nominal"]),int(row["sample"]); energy=float(row["total_energy_eV_cell"])
            counts={x:int(row[f"{x}_atoms"]) for x in ("Ga","Mg","N")}
        except (ValueError,TypeError) as exc: raise ValueError(f"invalid number in row {row.get('structure_id','')}") from exc
        mech=row["mechanism"]
        expected=(dict(Ga=180-2*k,Mg=3*k,N=180) if mech=="mgi" else dict(Ga=180-3*k,Mg=3*k,N=180-k) if mech=="vn" else None)
        if not row["structure_id"].strip() or not row["cohort"].strip() or not 1<=k<=60 or sample<1 or expected is None: raise ValueError("invalid structure identity, mechanism, or k")
        cohort = row["cohort"]
        if cohort != cohort.strip() or cohort in {"pooled", "top1", "top5", "top10"} or cohort.startswith("without_"):
            raise ValueError(f"invalid or reserved cohort name: {cohort!r}")
        if counts!=expected: raise ValueError(f"exact composition mismatch: {row['structure_id']}")
        if not math.isfinite(energy): raise ValueError("total energies must be finite")
        if row["energy_role"] not in ("single_point_energy","archived_relaxed_energy"): raise ValueError("unsupported energy_role")
        if row["eligibility"]!="sampled_replay_accepted": raise ValueError("row is not explicitly eligible for sampled replay")
        if any(row[x]!=ref[x] for x in ("reference_id","reference_sha256","protocol_id")): raise ValueError("reference/protocol identity mismatch")
        for x in ("source_sha256","reference_sha256"):
            if not is_sha256(row[x]): raise ValueError(f"invalid {x}")
        if row["cif_sha256"] and not is_sha256(row["cif_sha256"]): raise ValueError("invalid cif_sha256")
        key=(row["cohort"],mech,k,sample)
        if key in seen or row["structure_id"] in ids: raise ValueError("duplicate logical or structure ID")
        seen.add(key); ids.add(row["structure_id"])
        mix=reference_subtracted_energy(energy,"Mgi" if mech=="mgi" else "VN",k,eg,em)
        reference=math.fsum((counts["Ga"]*eg,(counts["Mg"]//3)*em))
        rows.append({"cohort":row["cohort"],"mechanism":mech,"k":k,"sample":sample,"structure_id":row["structure_id"],
            **counts,"atom_count":sum(counts.values()),"total_eV":energy,"reference_eV":reference,"mixing_eV":mix,
            "independent_abs_residual_eV":abs(mix-(energy-reference)),"source_sha256":row["source_sha256"],"cif_sha256":row["cif_sha256"],
            "nominal_mg_percent":100*counts["Mg"]/180,"actual_mg_cation_percent":100*counts["Mg"]/(counts["Ga"]+counts["Mg"]),
            "energy_role":row["energy_role"]})
    return rows,{**ref,"EGaN_fu":eg,"EMg3N2_fu":em}

def write_csv(path:Path, rows:list[dict[str,Any]], columns:tuple[str,...]|None=None)->None:
    path.parent.mkdir(parents=True,exist_ok=True)
    if columns is None: columns=tuple(rows[0]) if rows else ()
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=columns,extrasaction="ignore"); w.writeheader(); w.writerows(rows)

def analyze(
    raw_path: Path, ref_path: Path, outdir: Path, temperatures: tuple[float, ...] = TEMPS,
    *, chronological_cohorts: tuple[str, ...] = (),
) -> list[Path]:
    if not temperatures or any(not math.isfinite(t) or t <= 0 for t in temperatures):
        raise ValueError("temperatures must be finite and positive")
    if len(set(temperatures)) != len(temperatures):
        raise ValueError("temperatures must be unique")
    outputs = [outdir / name for name in OUTPUT_NAMES]
    for output in outputs:
        for source in (raw_path, ref_path):
            if output.resolve() == source.resolve() or (output.exists() and output.samefile(source)):
                raise ValueError(f"output overlaps an input: {output}")
    rows, ref = read_inputs(raw_path, ref_path)
    cohorts = tuple(sorted({r["cohort"] for r in rows}))
    if len(cohorts) < 2:
        raise ValueError("raw Showcase requires at least two cohorts for sensitivity analysis")
    if chronological_cohorts and (len(chronological_cohorts) != 3 or
                                  tuple(sorted(chronological_cohorts)) != cohorts):
        raise ValueError("chronological comparison requires all three distinct cohorts in order")
    strata = {(r["cohort"], r["mechanism"], r["k"]) for r in rows}
    loadings = sorted({r["k"] for r in rows})
    groups = [(mechanism, k) for mechanism in ("mgi", "vn") for k in loadings]
    for cohort in cohorts:
        for mechanism, k in groups:
            if (cohort, mechanism, k) not in strata:
                raise ValueError(f"missing stratum for cohort {cohort!r}, mechanism {mechanism}, k={k}")
    sets = {c: (c,) for c in cohorts}
    sets.update({f"without_{c}": tuple(x for x in cohorts if x != c) for c in cohorts})
    sets["pooled"] = cohorts
    stats = {}
    for mech,k in groups:
      for name,names in sets.items():
       ordered=sorted((r for r in rows if r["mechanism"]==mech and r["k"]==k and r["cohort"] in names),key=lambda r:(r["mixing_eV"],r["structure_id"]))
       for t in temperatures:
        q=summarize_sampled_energies([r["mixing_eV"] for r in ordered],t)
        stats[name,mech,k,t]={"ensemble":name,"mechanism":mech,"k":k,"T_K":t,"S":len(ordered),"minimum_id":ordered[0]["structure_id"],"minimum_cohort":ordered[0]["cohort"],
         "minimum_eV":ordered[0]["mixing_eV"],"FS_eV":q.F_sum_eV,"Fnorm_eV":q.F_norm_eV,"ESS":q.effective_sample_size,
         "top1_weight":q.max_weight,"top5_weight":math.fsum(sorted(q.weights,reverse=True)[:5]),"top10_weight":math.fsum(sorted(q.weights,reverse=True)[:10]),
         "reference_eV":ordered[0]["reference_eV"],"minimum_total_eV":ordered[0]["total_eV"],"FS_total_eV":q.F_sum_eV+ordered[0]["reference_eV"],"Fnorm_total_eV":q.F_norm_eV+ordered[0]["reference_eV"],
         **{f"{c}_weight":math.fsum(w for r,w in zip(ordered,q.weights,strict=True) if r["cohort"]==c) for c in cohorts}}
    for name in sets:
      for t in temperatures:
       for metric in ("minimum_eV","FS_eV","Fnorm_eV"):
        order=sorted((g for g in groups if (name,*g,t) in stats),key=lambda g:(stats[(name,*g,t)][metric],g))
        for rank,g in enumerate(order,1): stats[(name,*g,t)][metric.removesuffix("_eV")+"_rank"]=rank
    metrics=list(stats.values()); write_csv(outdir/"ensemble_metrics.csv",metrics)
    mixing=[{"cohort":r["cohort"],"structure_id":r["structure_id"],"mechanism":r["mechanism"],"k":r["k"],"sample":r["sample"],"Ga":r["Ga"],"Mg":r["Mg"],"N":r["N"],"atom_count":r["atom_count"],"cif_sha256":r["cif_sha256"],"total_eV":r["total_eV"],"reference_eV":r["reference_eV"],"mixing_eV":r["mixing_eV"],"independent_abs_residual_eV":r["independent_abs_residual_eV"],"nominal_mg_percent":r["nominal_mg_percent"],"actual_mg_cation_percent":r["actual_mg_cation_percent"]} for r in rows]
    write_csv(outdir/"mixing_energies.csv",mixing)
    gaps=[]
    for name in sets:
      for k in sorted({g[1] for g in groups}):
       for t in temperatures:
        if (name,"mgi",k,t) not in stats or (name,"vn",k,t) not in stats: continue
        m,v=stats[name,"mgi",k,t],stats[name,"vn",k,t]; rec={"ensemble":name,"k":k,"T_K":t,"GaN_exchange_FU_to_reservoir":k,"GaN_exchange_added_to_raw_gap_eV":k*ref["EGaN_fu"],"GaN_reference_eV_per_FU":ref["EGaN_fu"]}
        for metric in ("minimum","FS","Fnorm"):
         raw=v[f"{metric}_total_eV"]-m[f"{metric}_total_eV"]; balanced=v[f"{metric}_eV"]-m[f"{metric}_eV"]
         rec.update({f"delta_raw_{metric}_VN_minus_Mgi_eV":raw,f"delta_balanced_{metric}_VN_minus_Mgi_eV":balanced,f"delta_balanced_{metric}_eV_per_Mg":balanced/(3*k),f"GaN_threshold_for_{metric}_eV_per_FU":-raw/k,f"lower_{metric}_mechanism":"vn" if balanced<0 else "mgi" if balanced>0 else "tie"})
        gaps.append(rec)
    write_csv(outdir/"mechanism_gaps.csv",gaps)
    change=[]; gapchange=[]
    loo=tuple(f"without_{c}" for c in cohorts)
    pairs={"single_cohort":tuple(combinations(cohorts,2)),"leave_one_out_vs_full":tuple((n,"pooled") for n in loo),"leave_one_out_pairwise":tuple(combinations(loo,2))}
    if chronological_cohorts:
        first, _, last = chronological_cohorts
        pairs["chronological"] = tuple(combinations((first, f"without_{last}", "pooled"), 2))
    gapmap={(r["ensemble"],r["k"],r["T_K"]):r for r in gaps}
    for category,comparisons in pairs.items():
     for a,b in comparisons:
      for t in temperatures:
       for mech,k in groups:
        if (a,mech,k,t) not in stats or (b,mech,k,t) not in stats: continue
        x,y=stats[a,mech,k,t],stats[b,mech,k,t]
        change.append({"comparison":category,"from_ensemble":a,"to_ensemble":b,"T_K":t,"mechanism":mech,"k":k,"from_S":x["S"],"to_S":y["S"],"minimum_id_changed":x["minimum_id"]!=y["minimum_id"],**{f"delta_{m}_eV":y[f"{m}_eV"]-x[f"{m}_eV"] for m in ("minimum","FS","Fnorm")},**{f"{m}_rank_{end}":s[f"{m}_rank"] for m in ("minimum","FS","Fnorm") for end,s in (("from",x),("to",y))},"delta_ESS":y["ESS"]-x["ESS"],"delta_top1_weight":y["top1_weight"]-x["top1_weight"],**{f"delta_{c}_weight":y[f"{c}_weight"]-x[f"{c}_weight"] for c in cohorts}})
       for k in sorted({g[1] for g in groups}):
        if (a,k,t) in gapmap and (b,k,t) in gapmap:
         x,y=gapmap[a,k,t],gapmap[b,k,t]; gapchange.append({"comparison":category,"from_ensemble":a,"to_ensemble":b,"T_K":t,"k":k,**{f"delta_{m}_gap_eV":y[f"delta_balanced_{m}_VN_minus_Mgi_eV"]-x[f"delta_balanced_{m}_VN_minus_Mgi_eV"] for m in ("minimum","FS","Fnorm")},**{f"lower_{m}_{end}":g[f"lower_{m}_mechanism"] for m in ("minimum","FS","Fnorm") for end,g in (("from",x),("to",y))}})
    write_csv(outdir/"group_sensitivity.csv",change); write_csv(outdir/"gap_sensitivity.csv",gapchange)
    plots(outdir,stats,gaps,gapchange)
    manifest={"input_sha256":{"raw":digest(raw_path),"references":digest(ref_path)},"rows":len(rows),"cohorts":{c:sum(r["cohort"]==c for r in rows) for c in cohorts},"temperatures_K":list(temperatures),"chronological_cohorts":list(chronological_cohorts),"sample_measure":"equal_weight_finite_sample; ESS is weight concentration, not independent sample count","energy_limit":"archived relaxed energies support sampled replay only","denominator":"nominal Mg percent = Mg atoms / 180 parent cation sites; actual cation site percent Mg/(Ga+Mg) reported separately","gap":"F_norm(VN)-F_norm(Mgi); negative favors VN; equal nominal k compares different exact compositions with GaN reservoir exchange"}
    (outdir/"showcase_manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    return outputs

def plots(out:Path,stats:dict,gaps:list[dict],changes:list[dict])->None:
    ensure_agg(); import matplotlib.pyplot as plt
    temps=sorted({key[3] for key in stats}); ks=sorted({key[2] for key in stats if key[0]=="pooled"})
    cohorts=sorted({key[0] for key in stats if key[0]!="pooled" and not key[0].startswith("without_")})
    fig,axes=plt.subplots(1,2,figsize=(12,5.2),constrained_layout=True)
    for ax,mech in zip(axes,("mgi","vn")):
      for t in temps:
       pts=sorted((100*3*k/180,stats["pooled",mech,k,t]["Fnorm_eV"]) for k in ks if ("pooled",mech,k,t) in stats)
       if pts: ax.plot([x for x,y in pts],[y for x,y in pts],marker="o",lw=1.7,label=f"{t:g} K")
      ax.set_title(mechanism_label(mech)); ax.set_xlabel("Nominal Mg doping (% of 180 parent cation sites)"); ax.grid(alpha=.25); ax.legend(title="Temperature",frameon=False)
    axes[0].set_ylabel(f"Finite-sample normalized {F_NORM} (eV/cell)"); fig.suptitle("Pooled finite-sample equal-weight ensembles"); fig.savefig(out/"pooled_fnorm_vs_nominal_mg.png",dpi=320,bbox_inches="tight"); plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,5),constrained_layout=True)
    for t in temps:
      pts=sorted((100*3*r["k"]/180,r["delta_balanced_Fnorm_VN_minus_Mgi_eV"]) for r in gaps if r["ensemble"]=="pooled" and r["T_K"]==t)
      if pts: ax.plot([x for x,y in pts],[y for x,y in pts],marker="o",lw=1.7,label=f"{t:g} K")
    ax.axhline(0,color="#555",lw=.8); ax.set_xlabel("Nominal Mg doping (% of 180 parent cation sites)"); ax.set_ylabel(f"{BALANCED_GAP} (eV/cell)"); ax.set_title(f"Signed gap. Negative favors {VN_LABEL}"); ax.grid(alpha=.25); ax.legend(title="Temperature",frameon=False); fig.savefig(out/"pooled_signed_gap_vs_nominal_mg.png",dpi=320,bbox_inches="tight"); plt.close(fig)
    fig,axes=plt.subplots(1,len(cohorts),figsize=(15,4.8),sharey=True,constrained_layout=True)
    for ax,omitted in zip(axes,cohorts):
      a=f"without_{omitted}"
      for k in sorted({r["k"] for r in changes if r["comparison"]=="leave_one_out_vs_full"}):
       pts=sorted((r["T_K"],r["delta_Fnorm_gap_eV"]) for r in changes if r["comparison"]=="leave_one_out_vs_full" and r["from_ensemble"]==a and r["k"]==k)
       if pts: ax.plot([x for x,y in pts],[y for x,y in pts],marker="o",lw=1.4,label=f"k={k}")
      ax.axhline(0,color="#555",lw=.8); ax.set_title(f"Omit {omitted}"); ax.set_xlabel("Temperature (K)"); ax.grid(alpha=.25)
    axes[0].set_ylabel("Pooled minus leave-one-out gap (eV/cell)"); axes[-1].legend(title="Loading",frameon=False,ncol=2,loc="best"); fig.suptitle(f"Cohort sensitivity of signed {F_NORM} gap"); fig.savefig(out/"pooled_cohort_sensitivity.png",dpi=320,bbox_inches="tight"); plt.close(fig)

def main(argv:list[str]|None=None)->int:
    p=argparse.ArgumentParser(prog="ganmg raw-showcase"); p.add_argument("--input",type=Path,required=True); p.add_argument("--references",type=Path,required=True); p.add_argument("--outdir",type=Path,required=True); p.add_argument("--temperatures",default="1,100,298.15,500,1000"); p.add_argument("--chronological-cohort", action="append", default=[])
    a=p.parse_args(argv)
    paths=analyze(a.input,a.references,a.outdir,tuple(float(x) for x in a.temperatures.split(",")),
                  chronological_cohorts=tuple(a.chronological_cohort))
    for path in paths: print(path)
    return 0

if __name__=="__main__": raise SystemExit(main())

def synthetic_bundle(out:Path,seed:int=2401)->tuple[Path,Path]:
    """Create public teaching-only total energies to exercise the raw CSV path."""
    import random
    rng=random.Random(seed); refid="synthetic-reference-v1"; protocol="synthetic-sampled-v1"
    refpath=out/"synthetic_references.csv"; rawpath=out/"synthetic_raw_energies.csv"
    reference_digest=hashlib.sha256(b"SYNTHETIC QUICKSTART REFERENCE; teaching only").hexdigest()
    write_csv(refpath,[{"reference_id":refid,"reference_sha256":reference_digest,"GaN_eV_per_FU":-10.0,"Mg3N2_eV_per_FU":-18.0,"protocol_id":protocol}],REF)
    data=[]
    for gi,cohort in enumerate(("synthetic_A","synthetic_B","synthetic_C")):
      for mech in ("mgi","vn"):
       for k in range(1,7):
        counts=(dict(Ga=180-2*k,Mg=3*k,N=180) if mech=="mgi" else dict(Ga=180-3*k,Mg=3*k,N=180-k))
        reference=counts["Ga"]*-10.0+(counts["Mg"]//3)*-18.0
        for sample in range(1,13):
         mix=.015*k+(.006 if mech=="vn" else 0)+.001*gi+.0002*sample+rng.uniform(-.0001,.0001)
         energy=reference+mix; sid=f"synthetic-{cohort}-{mech}-k{k}-s{sample}"
         sha=hashlib.sha256(f"{sid}|{energy:.15g}".encode()).hexdigest()
         data.append({"schema_version":1,"structure_id":sid,"cohort":cohort,"mechanism":mech,"k_nominal":k,"sample":sample,
          "Ga_atoms":counts["Ga"],"Mg_atoms":counts["Mg"],"N_atoms":counts["N"],"total_energy_eV_cell":f"{energy:.15g}",
          "energy_role":"single_point_energy","eligibility":"sampled_replay_accepted","source_sha256":sha,"cif_sha256":"","reference_id":refid,
          "reference_sha256":reference_digest,"protocol_id":protocol})
    write_csv(rawpath,data,RAW); return rawpath,refpath
