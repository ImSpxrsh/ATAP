# TRUST 2027 audit package

Reproduces the audited numbers in the ACM TRUST 2027 student-symposium submission from tables
already committed in this repo. No raw data or network access needed; runs in about a minute.

```bash
# from the repo root
python paper/trust2027/audit_ablation.py   . paper/trust2027/audit
python paper/trust2027/audit_singlecell.py . paper/trust2027/audit
python paper/trust2027/make_figures.py     . paper/trust2027/figures paper/trust2027/audit
```

| Script | Reads | Writes | Paper |
|---|---|---|---|
| `audit_ablation.py` | `outputs/tables/TIPPING_points_{depmap,beataml}.csv` | `audit/ablation_audit.json` | Table 2, Fig. 1a |
| `audit_singlecell.py` | `outputs/tables/SC_cells.csv` | `audit/singlecell_donor_audit.json` | §5 |
| `make_figures.py` | `audit/ablation_audit.json`, `outputs/tables/M10_functional_vs_expression.csv` | `figures/fig_audit.{pdf,png}` | Fig. 1 |

Table 3 (baseline battery) is read directly from `outputs/tables/M12_baseline_battery.csv`.

## What the audit does

**Score under audit.** Within each cohort, with `rank` = percentile rank and `x` = log expression:
`G = rank(max(x_BCL2, x_MCL1, x_BCL2A1, x_BCL2L1))`, `E = 1 - rank(mean(x_BAX, x_BAK1))`,
`S = sqrt(G * E)` (same definition as `src/stratify.py`). Outcome: GDSC venetoclax LN_IC50
(DepMap, n=116) or ex vivo venetoclax AUC (Beat AML, n=367); higher = more resistant in both.

**Ablation.** Spearman ρ of `G`, `E`, `S` with resistance; 10,000 paired bootstrap resamples
(identical indices for all predictors, seed 20261201) give CIs for each ρ, for the paired
difference ρ(S) − ρ(G), and for the partial rank correlation of `E` with resistance given `G`;
10,000-draw permutation null on the outcome. The point estimates reproduce
`outputs/tables/ABLATION_susceptibility.csv` exactly.

**Single cell.** The original analysis (`src/singlecell.py`) ran a Mann–Whitney test on 3,434
malignant cells as if independent. Here the donor is the unit: per-donor medians for monocytic vs
other malignant cells (donors with ≥10 cells per group), exact Wilcoxon signed-rank across donors.
Result: 4/5 donors higher, 1 tie, p = 0.125, so the cell-level p-value is withdrawn.

## Caveats
- The executioner axis here is an expression proxy, not the mutation/deletion call used by the
  M3 confounder model and M4 specification curve.
- `results/glioblastoma/` is not used (see `docs/NOTES.md`: contamination from another project).
- Regenerating the input tables from raw DepMap/GDSC/Beat AML data requires the full pipeline and
  public downloads described in `data/raw/MANIFEST.md`.
