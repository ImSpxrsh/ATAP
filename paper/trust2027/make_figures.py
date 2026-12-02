"""Draw the ablation panel from audited bootstrap results."""
import sys, json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

out, audit = (pathlib.Path(a) for a in sys.argv[1:3])
out.mkdir(parents=True, exist_ok=True)
BLUE, ORANGE, GRAY, INK, MUTED = "#2a78d6", "#eb6834", "#a3a29a", "#1f1f1e", "#6b6a63"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 7.5, "axes.edgecolor": MUTED,
    "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
    "axes.spines.right": False, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6})

A = {r["cohort"]: r for r in json.load(open(audit / "ablation_audit.json"))["results"]}
rows = [("Guardian only  G", "guardian_only_rho", "guardian_only_ci"),
        ("Executioner only  E", "executioner_only_rho", "executioner_only_ci"),
        ("Composite  S", "combined_S_rho", "combined_S_ci"),
        ("Paired Δρ (S − G)", "delta_S_minus_G", "delta_ci"),
        ("Partial ρ (E | G)", "partial_rho_E_given_G", "partial_ci")]

fig, ax1 = plt.subplots(figsize=(3.33, 2.05))
for j, (cohort, col, lab) in enumerate([("depmap", BLUE, "DepMap lines (n=116)"), ("beataml", ORANGE, "Beat AML samples (n=367)")]):
    r = A[cohort]
    for i, (_, k, ci) in enumerate(rows):
        y = len(rows) - 1 - i + (0.14 if j == 0 else -0.14)
        lo, hi = r[ci]
        ax1.plot([lo, hi], [y, y], color=col, lw=1.1)
        ax1.plot(r[k], y, "o", ms=3.6, color=col, mec="white", mew=0.5, label=lab if i == 0 else None)
ax1.axvline(0, color=MUTED, lw=0.6)
ax1.axhline(1.5, color=GRAY, lw=0.4, ls=":")
ax1.set_yticks(range(len(rows))); ax1.set_yticklabels([r[0] for r in rows][::-1])
ax1.set_xlabel("Spearman ρ (95% CI)")
fig.legend(*ax1.get_legend_handles_labels(), frameon=False, fontsize=6, loc="upper center", ncol=2)
fig.subplots_adjust(left=0.36, right=0.97, bottom=0.19, top=0.84)
fig.savefig(out / "fig_audit.pdf"); fig.savefig(out / "fig_audit.png", dpi=200)
print("ok")
