"""Reproducible ablation audit of the two-axis ATAP susceptibility score.

Inputs (released in the ATAP repo): outputs/tables/TIPPING_points_{depmap,beataml}.csv
  guardian_dependence      G = within-cohort percentile rank of max(expr BCL2, MCL1, BCL2A1, BCL2L1)
  executioner_availability A = within-cohort percentile rank of mean(expr BAX, BAK1)
  r                        response: GDSC venetoclax LN_IC50 (DepMap) / ex vivo venetoclax AUC (Beat AML);
                           higher = more resistant in both cohorts
Score:  E = 1 - A ;  S = sqrt(G * E)
Usage:  python audit_ablation.py <ATAP repo> <out dir>
"""
import sys, json, pathlib
import numpy as np, pandas as pd
from scipy import stats

repo, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
SEED, NB, NP = 20261201, 10000, 10000
rows = []
for cohort in ["depmap", "beataml"]:
    d = pd.read_csv(repo / f"outputs/tables/TIPPING_points_{cohort}.csv").dropna()
    G = d.guardian_dependence.values; E = 1 - d.executioner_availability.values
    y = d.r.values; S = np.sqrt(G * E); n = len(y)
    preds = {"guardian_only": G, "executioner_only": E, "combined_S": S}
    rk = {k: stats.rankdata(v) for k, v in preds.items()}; ry = stats.rankdata(y)
    rho = lambda a, b: np.corrcoef(a, b)[0, 1]
    rng = np.random.default_rng(SEED)
    # permutation null: shuffle response, recompute Spearman (rank of y is permuted)
    perm = {k: 0 for k in preds}
    obs = {k: rho(rk[k], ry) for k in preds}
    for _ in range(NP):
        yp = rng.permutation(ry)
        for k in preds:
            perm[k] += abs(rho(rk[k], yp)) >= abs(obs[k])
    # paired bootstrap: identical resample indices for all predictors
    boot = {k: np.empty(NB) for k in preds}
    for b in range(NB):
        i = rng.integers(0, n, n)
        yb = stats.rankdata(y[i])
        for k, v in preds.items():
            boot[k][b] = rho(stats.rankdata(v[i]), yb)
    diff = boot["combined_S"] - boot["guardian_only"]
    # incremental association of E beyond G: partial Spearman (rank residuals)
    def resid(a, b):
        X = np.c_[np.ones(n), b]; return a - X @ np.linalg.lstsq(X, a, rcond=None)[0]
    pr = rho(resid(rk["executioner_only"], rk["guardian_only"]), resid(ry, rk["guardian_only"]))
    pr_boot = np.empty(NB)
    rng2 = np.random.default_rng(SEED + 1)
    for b in range(NB):
        i = rng2.integers(0, n, n)
        gb, eb, yb = (stats.rankdata(x[i]) for x in (G, E, y))
        X = np.c_[np.ones(n), gb]
        r1 = eb - X @ np.linalg.lstsq(X, eb, rcond=None)[0]; r2 = yb - X @ np.linalg.lstsq(X, yb, rcond=None)[0]
        pr_boot[b] = rho(r1, r2)
    row = {"cohort": cohort, "n": n, "outcome": "LN_IC50 (GDSC)" if cohort == "depmap" else "ex vivo AUC",
           "orientation": "higher = more resistant"}
    for k in preds:
        lo, hi = np.percentile(boot[k], [2.5, 97.5])
        row |= {f"{k}_rho": obs[k], f"{k}_ci": [lo, hi], f"{k}_perm_p": (perm[k] + 1) / (NP + 1)}
    row |= {"delta_S_minus_G": obs["combined_S"] - obs["guardian_only"],
            "delta_ci": list(np.percentile(diff, [2.5, 97.5])),
            "share_boot_S_ge_G": float((diff >= 0).mean()),
            "partial_rho_E_given_G": pr, "partial_ci": list(np.percentile(pr_boot, [2.5, 97.5]))}
    rows.append(row)
json.dump({"seed": SEED, "n_boot": NB, "n_perm": NP, "results": rows}, open(out / "ablation_audit.json", "w"), indent=2, default=float)
for r in rows:
    print(r["cohort"], r["n"])
    for k in ["guardian_only", "executioner_only", "combined_S"]:
        print(f"  {k:17s} rho={r[k+'_rho']:+.3f} CI=[{r[k+'_ci'][0]:+.3f},{r[k+'_ci'][1]:+.3f}] perm_p={r[k+'_perm_p']:.4f}")
    print(f"  S-G delta={r['delta_S_minus_G']:+.3f} CI=[{r['delta_ci'][0]:+.3f},{r['delta_ci'][1]:+.3f}] share(S>=G)={r['share_boot_S_ge_G']:.3f}")
    print(f"  partial rho(E|G)={r['partial_rho_E_given_G']:+.3f} CI=[{r['partial_ci'][0]:+.3f},{r['partial_ci'][1]:+.3f}]")
