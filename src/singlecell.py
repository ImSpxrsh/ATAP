#!/usr/bin/env python3
"""Single-cell layer — guardian/executioner state across AML cell states (van Galen 2019).

Data: van Galen et al., Cell 2019, GSE116256 — scRNA-seq AML atlas with per-cell malignant
cell-state annotations (HSC-like, GMP-like, ProMono-like, Mono-like, …). The digital
expression matrices (.dem) + annotations (.anno) are public on GEO.

Question: do monocytic malignant cells sit in a different region of the guardian/executioner
plane than other malignant cells? Our bulk discrimination battery found a monocytic signature
dominates venetoclax resistance, so a guardian (MCL-1) shift in monocytic cells would be a
plausible cell-level mechanism.

Unit of inference: the DONOR, not the cell. Cells from one patient are not independent, so a
test over pooled cells (Mann-Whitney on ~3,400 cells) overstates the evidence. Inference here
uses per-donor medians and an exact Wilcoxon signed-rank test across donors (`donor_level`).
The pooled cell-level test is kept only as a descriptive summary. With 5 evaluable donors the
smallest attainable two-sided p is 0.0625, so this layer is descriptive / hypothesis-generating.

Honest scope: expression-based cell states; a per-cell susceptibility MAP, not efficacy.
Runs on a subset of diagnosis (D0) AML samples for tractability (labelled).

Usage:
  python src/singlecell.py               full run from raw GEO files (data/raw/scrna/extract)
  python src/singlecell.py --donor-only  recompute the donor-level test from the committed
                                         outputs/tables/SC_cells.csv (no raw data needed)
"""
from __future__ import annotations
import glob, gzip
from pathlib import Path
import warnings
import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, wilcoxon
import yaml

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
CFG = yaml.safe_load((ROOT / "config.yaml").read_text())
PROC = ROOT / CFG["paths"]["data_processed"]
LOGS = ROOT / CFG["paths"]["outputs_logs"]
TABLES = ROOT / CFG["paths"]["outputs_tables"]
SC = ROOT / "data" / "raw" / "scrna" / "extract"
GUARDIANS = ["BCL2", "MCL1", "BCL2A1", "BCL2L1"]
EXEC = ["BAX", "BAK1"]
PANEL = GUARDIANS + EXEC + ["PMAIP1", "BCL2L11"]
N_SAMPLES = 8  # diagnosis (D0) AML samples to pool (tractable, labelled)
DONOR_FEATURES = ["guardian_dependence", "MCL1", "BCL2", "executioner_availability", "bypass_score"]
MIN_CELLS = 10  # per group, per donor, for a donor to be evaluable


def donor_level(mal: pd.DataFrame, features=DONOR_FEATURES, min_cells: int = MIN_CELLS):
    """Donor-level comparison of monocytic vs other malignant cells.

    For each donor with >= min_cells cells in both groups, take the difference of group medians.
    Across donors, run an exact two-sided Wilcoxon signed-rank test on the non-zero differences.
    Returns (per_donor DataFrame, summary DataFrame indexed by feature)."""
    per, summ = [], []
    for feat in features:
        if feat not in mal.columns:
            continue
        deltas = []
        for s, sub in mal.groupby("sample"):
            mo = sub[sub["monocytic"].astype(bool)][feat]
            ot = sub[~sub["monocytic"].astype(bool)][feat]
            if len(mo) >= min_cells and len(ot) >= min_cells:
                d = float(mo.median() - ot.median())
                deltas.append(d)
                per.append({"feature": feat, "donor": s, "n_mono": len(mo), "n_other": len(ot),
                            "mono_median": float(mo.median()), "other_median": float(ot.median()),
                            "delta_median": d})
        nz = [d for d in deltas if d != 0]
        p = float(wilcoxon(nz, alternative="two-sided", method="exact").pvalue) if nz else float("nan")
        summ.append({"feature": feat, "n_donors": len(deltas),
                     "n_higher": sum(d > 0 for d in deltas), "n_equal": sum(d == 0 for d in deltas),
                     "n_lower": sum(d < 0 for d in deltas), "wilcoxon_exact_p": p})
    return pd.DataFrame(per), pd.DataFrame(summ).set_index("feature")


def donor_report_lines(mal: pd.DataFrame, summ: pd.DataFrame) -> list[str]:
    lines = [f"## Donor-level test (unit of inference = donor; {mal['sample'].nunique()} donors "
             f"contribute malignant cells, donors with >={MIN_CELLS} cells per group evaluable)",
             "Per-donor difference of medians (monocytic − other malignant); exact two-sided "
             "Wilcoxon signed-rank across donors on non-zero differences.", "",
             "| feature | evaluable donors | higher | equal | lower | exact p |",
             "|---------|------------------|--------|-------|-------|---------|"]
    for f, r in summ.iterrows():
        lines.append(f"| {f} | {int(r['n_donors'])} | {int(r['n_higher'])} | {int(r['n_equal'])} | "
                     f"{int(r['n_lower'])} | {r['wilcoxon_exact_p']:.3g} |")
    lines += ["", "**Reading:** monocytic malignant cells tend to show higher guardian dependence, "
              "but with this few donors no comparison reaches significance at the donor level; the "
              "pattern is descriptive and hypothesis-generating. Executioner-availability medians are "
              "identical within donors, consistent with single-cell dropout of BAX/BAK1 rather than "
              "evidence of equal executioner function. Expression-based cell-state map; no efficacy claim."]
    return lines


def run_donor_only():
    """Recompute the donor-level test from the committed SC_cells.csv (no raw data)."""
    cells = pd.read_csv(TABLES / "SC_cells.csv", index_col=0)
    mal = cells[cells["malignant"].astype(bool)]
    per, summ = donor_level(mal)
    per.to_csv(TABLES / "SC_donor_level.csv", index=False)
    summ.to_csv(TABLES / "SC_donor_level_summary.csv")
    lines = donor_report_lines(mal, summ)
    print("\n".join(lines))
    return per, summ


def _load_sample(dem_path: Path, anno_path: Path) -> pd.DataFrame | None:
    # .dem: rows = genes (col 0 = Gene), cols = cells; counts
    dem = pd.read_csv(dem_path, sep="\t", index_col=0)
    genes = [g for g in PANEL if g in dem.index]
    if len(genes) < 5:
        return None
    sub = dem.loc[genes]                     # genes x cells (panel only)
    total = dem.sum(axis=0).replace(0, np.nan)   # per-cell total counts
    cpm = (sub / total) * 1e4
    logn = np.log1p(cpm).T                    # cells x panel genes
    anno = pd.read_csv(anno_path, sep="\t", index_col=0)
    ctcol = "CellType" if "CellType" in anno.columns else anno.columns[0]
    logn["CellType"] = anno[ctcol].reindex(logn.index)
    logn["sample"] = dem_path.name.split(".")[0]
    return logn.dropna(subset=["CellType"])


def load_pool() -> pd.DataFrame:
    dems = sorted(glob.glob(str(SC / "*-D0.dem.txt")))[:N_SAMPLES]
    frames = []
    for d in dems:
        a = d.replace(".dem.txt", ".anno.txt")
        if Path(a).exists():
            f = _load_sample(Path(d), Path(a))
            if f is not None:
                frames.append(f)
    if not frames:
        raise FileNotFoundError("No extracted van Galen D0 samples found in data/raw/scrna/extract")
    df = pd.concat(frames, ignore_index=False)
    return df


def run():
    df = load_pool()
    g = [x for x in GUARDIANS if x in df.columns]
    e = [x for x in EXEC if x in df.columns]
    # per-cell axes (rank within the pooled malignant+normal cells)
    df["guardian_dependence"] = df[g].max(axis=1).rank(pct=True)
    df["executioner_availability"] = df[e].mean(axis=1).rank(pct=True)
    df["bypass_score"] = df["guardian_dependence"] * (1 - df["executioner_availability"])

    # malignant cells carry a "-like" suffix in van Galen; monocytic = contains 'Mono'
    ct = df["CellType"].astype(str)
    df["malignant"] = ct.str.contains("-like")
    df["monocytic"] = ct.str.contains("Mono", case=False)

    # aggregate by cell type
    agg = df.groupby("CellType").agg(
        n=("MCL1", "size"),
        MCL1=("MCL1", "mean"), BCL2=("BCL2", "mean"),
        guardian=("guardian_dependence", "mean"),
        exec_avail=("executioner_availability", "mean"),
        bypass=("bypass_score", "mean")).sort_values("bypass", ascending=False)
    agg.to_csv(TABLES / "SC_celltype_profile.csv")
    df[["CellType", "sample", "malignant", "monocytic", "guardian_dependence",
        "executioner_availability", "bypass_score", "MCL1", "BCL2", "BAX"]].to_csv(
        TABLES / "SC_cells.csv")

    # descriptive cell-level summary: monocytic vs non-monocytic MALIGNANT cells.
    # These p-values treat cells as independent and are NOT used for inference (see donor_level).
    mal = df[df["malignant"]]
    mono = mal[mal["monocytic"]]
    prim = mal[~mal["monocytic"]]
    tests = {}
    for feat in ["MCL1", "BCL2", "guardian_dependence", "executioner_availability", "bypass_score"]:
        if len(mono) > 10 and len(prim) > 10:
            u, p = mannwhitneyu(mono[feat], prim[feat])
            tests[feat] = {"mono_median": float(mono[feat].median()),
                           "prim_median": float(prim[feat].median()), "p": float(p)}
    pd.DataFrame(tests).T.to_csv(TABLES / "SC_mono_vs_primitive.csv")

    # --- within-donor descriptive table (cell-level p within each donor; not used for inference) ---
    per = []
    for s, sub in mal.groupby("sample"):
        mo = sub[sub["monocytic"]]; pr = sub[~sub["monocytic"]]
        if len(mo) >= 10 and len(pr) >= 10:
            u, p = mannwhitneyu(mo["guardian_dependence"], pr["guardian_dependence"])
            per.append({"sample": s, "n_mono": len(mo), "n_prim": len(pr),
                        "mono_guardian": float(mo["guardian_dependence"].median()),
                        "prim_guardian": float(pr["guardian_dependence"].median()),
                        "delta": float(mo["guardian_dependence"].median() - pr["guardian_dependence"].median()),
                        "p": float(p)})
    per_df = pd.DataFrame(per)
    per_df.to_csv(TABLES / "SC_per_patient.csv", index=False)
    donor_per, donor_summ = donor_level(mal)
    donor_per.to_csv(TABLES / "SC_donor_level.csv", index=False)
    donor_summ.to_csv(TABLES / "SC_donor_level_summary.csv")

    lines = ["# Single-cell layer — guardian/executioner state across AML cell states",
             f"(van Galen 2019, GSE116256; pooled {df['sample'].nunique()} diagnosis samples, "
             f"{len(df):,} cells, {df['malignant'].sum():,} malignant).", "",
             "## Cell-type profile (top by 'bypass' = guardian-high × executioner-low)",
             "| CellType | n | MCL1 | BCL2 | guardian | exec avail | bypass |",
             "|----------|---|------|------|----------|-----------|--------|"]
    for ctn, r in agg.head(10).iterrows():
        lines.append(f"| {ctn} | {int(r['n'])} | {r['MCL1']:.2f} | {r['BCL2']:.2f} | "
                     f"{r['guardian']:.2f} | {r['exec_avail']:.2f} | {r['bypass']:.3f} |")
    lines += ["", f"## Cell-level summary — monocytic vs other MALIGNANT cells "
              f"(n_mono={len(mono):,}, n_other={len(prim):,})",
              "Descriptive only: these Mann-Whitney p-values treat cells as independent and "
              "overstate the evidence. Use the donor-level test below for inference.", "",
              "| feature | monocytic median | primitive median | p |",
              "|---------|------------------|------------------|---|"]
    for f, t in tests.items():
        lines.append(f"| {f} | {t['mono_median']:.3f} | {t['prim_median']:.3f} | {t['p']:.2e} |")
    lines += [""] + donor_report_lines(mal, donor_summ)
    lines += ["", "## Within-donor descriptive table (guardian dependence)",
              "Cell-level p within each donor; descriptive only.", "",
              "| sample | n_mono | n_other | Δ guardian (mono−other) | cell-level p |",
              "|--------|--------|---------|-------------------------|--------------|"]
    for _, r in per_df.iterrows():
        lines.append(f"| {r['sample']} | {int(r['n_mono'])} | {int(r['n_prim'])} | "
                     f"{r['delta']:+.3f} | {r['p']:.2e} |")
    (LOGS / "SC_report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return agg, tests


if __name__ == "__main__":
    import sys
    if "--donor-only" in sys.argv:
        run_donor_only()
    else:
        run()
