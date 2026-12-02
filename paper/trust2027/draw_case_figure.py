"""Draw the manuscript figure from the checked audit JSON files."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter

audit_dir = Path(sys.argv[1])
output = Path(sys.argv[2])
donors = json.loads((audit_dir / "singlecell_donor_audit.json").read_text())
depmap = json.loads((audit_dir / "ablation_audit.json").read_text())["results"][0]
beataml = json.loads((audit_dir / "beataml_patient_audit.json").read_text())["estimates"]
assert depmap["cohort"] == "depmap"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "pdf.fonttype": 42})
figure, (singlecell, ablation) = plt.subplots(1, 2, figsize=(7.1, 1.58))
figure.subplots_adjust(left=0.14, right=0.98, top=0.83, bottom=0.27, wspace=0.58)
for axis in (singlecell, ablation):
    axis.axvline(0, color="#666666", linewidth=0.8, linestyle="--", zorder=1)
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.tick_params(axis="y", length=0, pad=5)
    axis.tick_params(axis="x", length=3, pad=3)
    axis.spines["bottom"].set_color("#888888")

deltas = sorted(row["delta_median"] for row in donors["features"]["guardian_dependence"]["donors"])
singlecell.scatter(deltas, range(len(deltas)), color="#145579", s=21, zorder=3)
singlecell.set_yticks(range(len(deltas)), [f"Donor {i}" for i in range(1, len(deltas) + 1)])
singlecell.set_ylim(len(deltas) - 0.65, -0.35)
singlecell.set_xlim(-0.035, 0.43)
singlecell.set_xticks([0, 0.1, 0.2, 0.3, 0.4])
singlecell.set_xlabel("Within-donor median rank difference")
singlecell.set_title("(a) Guardian rank by donor", loc="left", fontweight="bold", fontsize=9)

beataml_delta = beataml["geometric_minus_guardian"]
contrasts = [
    (depmap["delta_S_minus_G"], depmap["delta_ci"]),
    (beataml_delta["sample_rho_or_difference"], beataml_delta["patient_cluster_ci95"]),
]
for y, (estimate, (low, high)) in enumerate(contrasts):
    ablation.errorbar(
        estimate, y, xerr=[[estimate - low], [high - estimate]],
        fmt="o", color="#843d26", capsize=3, linewidth=1.1, markersize=4, zorder=3,
    )
ablation.set_yticks([0, 1], ["DepMap", "Beat AML"])
ablation.set_ylim(1.55, -0.55)
ablation.set_xlim(-0.34, 0.085)
ablation.set_xticks([-0.3, -0.2, -0.1, 0])
ablation.xaxis.set_major_formatter(FormatStrFormatter("%.1f"))
ablation.set_xlabel(r"Paired Spearman $\Delta\rho$ ($S-G$)")
ablation.set_title("(b) Adding the executioner feature", loc="left", fontweight="bold", fontsize=9)
figure.savefig(output)
