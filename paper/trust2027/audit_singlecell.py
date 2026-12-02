"""Donor-level re-analysis of the single-cell comparison (van Galen 2019, as released in the ATAP repo).
The original test treated 3,434 malignant cells as independent (Mann-Whitney on cells). Here the donor is the
unit: per-donor medians for monocytic vs non-monocytic malignant cells, donors with >=10 cells in each group,
then an exact Wilcoxon signed-rank test across donors.  Usage: python audit_singlecell.py <ATAP repo> <out dir>"""
import sys, json, pathlib
import warnings
import pandas as pd
from scipy import stats
from statsmodels.formula.api import mixedlm

from check_manifest import check_independent_groups
repo, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
d = pd.read_csv(repo / "outputs/tables/SC_cells.csv", index_col=0)
m = d.loc[d.malignant].copy()
m["monocytic_indicator"] = m.monocytic.astype(int)
res = {"n_cells_malignant": int(len(m)), "n_donors_malignant": int(m["sample"].nunique()), "features": {}}
guardian = "guardian_dependence"
# Keep the historical calculation below so its reported result can be reproduced.
# The guarded path checks the donor IDs of the exact frame passed to the test.
def guarded_mannwhitney(rows, feature, condition, group_key):
    check_independent_groups(rows[group_key])
    return stats.mannwhitneyu(
        rows.loc[rows[condition], feature],
        rows.loc[~rows[condition], feature],
        alternative="two-sided",
    )


try:
    guarded_mannwhitney(m, guardian, "monocytic", "sample")
except ValueError as exc:
    res["original_test_runtime_check"] = {"blocked": True, "diagnostic": str(exc)}
else:
    raise RuntimeError("The historical pooled test unexpectedly passed the donor check")

pooled = stats.mannwhitneyu(
    m.loc[m.monocytic, guardian], m.loc[~m.monocytic, guardian], alternative="two-sided"
)
res["original_cell_level_guardian_test"] = {
    "U": float(pooled.statistic),
    "p": float(pooled.pvalue),
    "interpretation": "Reproduction only. The test treats clustered cells as independent.",
}


def donor_differences(feature, min_cells):
    rows = []
    for s, g in m.groupby("sample"):
        mo, pr = g[g.monocytic][feature], g[~g.monocytic][feature]
        if len(mo) >= min_cells and len(pr) >= min_cells:
            rows.append({"donor": s, "n_mono": len(mo), "n_other": len(pr), "delta_median": float(mo.median() - pr.median())})
    return pd.DataFrame(rows)


def summarize(t):
    nz = t.delta_median[t.delta_median != 0]
    p = float(stats.wilcoxon(nz, alternative="two-sided", method="exact").pvalue) if len(nz) else None
    return {"n_donors": len(t), "n_positive": int((t.delta_median > 0).sum()),
        "n_zero": int((t.delta_median == 0).sum()), "wilcoxon_exact_p_nonzero": p}


for feat in [guardian, "MCL1", "executioner_availability"]:
    differences = donor_differences(feat, 10)
    res["features"][feat] = {"donors": differences.to_dict("records"), **summarize(differences)}
res["guardian_donor_threshold_sensitivity"] = [
    {"min_cells_per_group": threshold, **summarize(donor_differences(guardian, threshold))}
    for threshold in (1, 5, 10, 20)
]
guardian_deltas = donor_differences(guardian, 10)["delta_median"]
leave_one_out = [float(guardian_deltas.drop(i).median()) for i in guardian_deltas.index]
res["guardian_leave_one_donor_out_median_range"] = [min(leave_one_out), max(leave_one_out)]
def fit_guardian_model(rows, optimizer):
    model = mixedlm(
        "guardian_dependence ~ monocytic_indicator",
        rows,
        groups=rows["sample"],
        re_formula="~monocytic_indicator",
        missing="raise",
    )
    with warnings.catch_warnings(record=True) as messages:
        warnings.simplefilter("always")
        fit = model.fit(reml=True, method=optimizer)
    if not fit.converged:
        raise RuntimeError(f"Mixed model failed to converge with {optimizer}")
    return {
        "monocytic_coefficient": round(float(fit.fe_params["monocytic_indicator"]), 4),
        "boundary_warning": any("boundary" in str(item.message).lower() for item in messages),
    }


eligible = donor_differences(guardian, 10)["donor"]
res["guardian_mixed_model"] = [
    {
        "min_cells_per_group": minimum,
        "n_cells": len(rows),
        "n_donors": int(rows["sample"].nunique()),
        "fits": {method: fit_guardian_model(rows, method) for method in ("lbfgs", "powell")},
    }
    for minimum, rows in ((1, m), (10, m[m["sample"].isin(eligible)]))
]
print("Original pooled-cell p:", res["original_cell_level_guardian_test"]["p"])
print("Donor threshold checks:", res["guardian_donor_threshold_sensitivity"])
print("Leave-one-donor-out median range:", res["guardian_leave_one_donor_out_median_range"])
json.dump(res, open(out / "singlecell_donor_audit.json", "w"), indent=2)
