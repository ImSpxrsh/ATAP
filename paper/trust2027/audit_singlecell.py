"""Donor-level re-analysis of the single-cell comparison (van Galen 2019, as released in the ATAP repo).
The original test treated 3,434 malignant cells as independent (Mann-Whitney on cells). Here the donor is the
unit: per-donor medians for monocytic vs non-monocytic malignant cells, donors with >=10 cells in each group,
then an exact Wilcoxon signed-rank test across donors.  Usage: python audit_singlecell.py <ATAP repo> <out dir>"""
import sys, json, pathlib
import pandas as pd
from scipy import stats
repo, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
d = pd.read_csv(repo / "outputs/tables/SC_cells.csv", index_col=0)
m = d[d.malignant]
res = {"n_cells_malignant": int(len(m)), "n_donors_malignant": int(m["sample"].nunique()), "features": {}}
for feat in ["guardian_dependence", "MCL1", "executioner_availability"]:
    rows = []
    for s, g in m.groupby("sample"):
        mo, pr = g[g.monocytic][feat], g[~g.monocytic][feat]
        if len(mo) >= 10 and len(pr) >= 10:
            rows.append({"donor": s, "n_mono": len(mo), "n_other": len(pr), "delta_median": float(mo.median() - pr.median())})
    t = pd.DataFrame(rows)
    nz = t.delta_median[t.delta_median != 0]
    p = float(stats.wilcoxon(nz, alternative="two-sided", method="exact").pvalue) if len(nz) else None
    res["features"][feat] = {"donors": rows, "n_donors": len(t), "n_positive": int((t.delta_median > 0).sum()),
        "n_zero": int((t.delta_median == 0).sum()), "wilcoxon_exact_p_nonzero": p}
    print(feat, t.round(3).to_dict("records"), "pos", res["features"][feat]["n_positive"], "/", len(t), "p", p)
json.dump(res, open(out / "singlecell_donor_audit.json", "w"), indent=2)
