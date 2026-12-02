"""Regenerate the paper figure.
Usage: python make_figures.py <ATAP repo dir> <out dir> <audit dir>
Panel (a) reads audit/ablation_audit.json (written by audit_ablation.py).
Panel (b) reads outputs/tables/M10_functional_vs_expression.csv from the ATAP repo."""
import sys, json, pathlib
import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

repo, out, audit = (pathlib.Path(a) for a in sys.argv[1:4])
BLUE, ORANGE, GRAY, INK, MUTED = "#2a78d6", "#eb6834", "#a3a29a", "#1f1f1e", "#6b6a63"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 7.5, "axes.edgecolor": MUTED,
    "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
    "axes.spines.right": False, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6})

A = {r["cohort"]: r for r in json.load(open(audit / "ablation_audit.json"))["results"]}
rows = [("Guardian only  G", "guardian_only_rho", "guardian_only_ci"),
        ("Executioner only  E", "executioner_only_rho", "executioner_only_ci"),
        ("Combined  S = √(G·E)", "combined_S_rho", "combined_S_ci"),
        ("Paired Δρ (S − G)", "delta_S_minus_G", "delta_ci"),
        ("Partial ρ (E | G)", "partial_rho_E_given_G", "partial_ci")]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 1.95), gridspec_kw={"width_ratios": [1.15, 1]})
for j, (cohort, col, lab) in enumerate([("depmap", BLUE, "DepMap lines (n=116)"), ("beataml", ORANGE, "Beat AML patients (n=367)")]):
    r = A[cohort]
    for i, (_, k, ci) in enumerate(rows):
        y = len(rows) - 1 - i + (0.14 if j == 0 else -0.14)
        lo, hi = r[ci]
        ax1.plot([lo, hi], [y, y], color=col, lw=1.1)
        ax1.plot(r[k], y, "o", ms=3.6, color=col, mec="white", mew=0.5, label=lab if i == 0 else None)
ax1.axvline(0, color=MUTED, lw=0.6)
ax1.axhline(1.5, color=GRAY, lw=0.4, ls=":")
ax1.set_yticks(range(len(rows))); ax1.set_yticklabels([r[0] for r in rows][::-1])
ax1.set_xlabel("Spearman ρ with resistance (95% bootstrap CI)")
ax1.legend(frameon=False, fontsize=6, loc="center right", bbox_to_anchor=(1.0, 0.70))
ax1.set_title("(a) Ablation audit of S (paired resamples)", fontsize=7.5, color=INK)

f = pd.read_csv(repo / "outputs/tables/M10_functional_vs_expression.csv")
f = f[(f.drug == "Venetoclax") & (f.metric == "AUC")]
genes = ["BCL2", "MCL1", "BCL2L1", "BAX", "BAK1"]
for i, (ro, col, lab) in enumerate([("expr", GRAY, "mRNA expression (n=113)"), ("func", BLUE, "CRISPR dependency (n=63)")]):
    d = f[f.readout == ro].set_index("gene").loc[genes]
    xs = [k + (i - 0.5) * 0.34 for k in range(len(genes))]
    ax2.errorbar(xs, d.rho, yerr=[d.rho - d.ci_lo, d.ci_hi - d.rho], fmt="o", ms=3.2, color=col,
                 ecolor=col, elinewidth=0.8, capsize=1.5, label=lab, mec="white", mew=0.5)
ax2.axhline(0, color=MUTED, lw=0.6); ax2.set_xticks(range(len(genes))); ax2.set_xticklabels(genes, fontsize=6.5)
ax2.set_ylim(-1.05, 0.85); ax2.set_ylabel("ρ with venetoclax AUC")
ax2.legend(frameon=False, fontsize=6, loc="lower right")
ax2.set_title("(b) Proxy vs functional readout (cell lines)", fontsize=7.5, color=INK)
fig.tight_layout(pad=0.3)
fig.savefig(out / "fig_audit.pdf"); fig.savefig(out / "fig_audit.png", dpi=200)
print("ok")
