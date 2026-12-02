"""Draw the Beat AML specimen multiplicity and row-duplication diagnostic."""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from audit_invariance import Case, beataml_rows, fit_beataml, ordered_rows


def draw(repo, workbook, output):
    rows = ordered_rows(beataml_rows(repo, workbook))
    four_copies = rows.loc[rows.index.repeat(4)].reset_index(drop=True)
    patient_counts = rows.groupby("unit").size().value_counts().sort_index()
    labels = ["Rows, original", "Rows, four copies", "Patients, original", "Patients, four copies"]
    row_case = Case("row", True, method="row")
    patient_case = Case("patient", False)
    runs = [(rows, row_case), (four_copies, row_case),
            (rows, patient_case), (four_copies, patient_case)]

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "pdf.fonttype": 42})
    figure, (counts, intervals) = plt.subplots(1, 2, figsize=(7.1, 1.62))
    figure.subplots_adjust(left=0.085, right=0.98, top=0.83, bottom=0.27, wspace=0.77)
    for axis in (counts, intervals):
        axis.spines[["top", "right"]].set_visible(False)
        axis.tick_params(axis="x", length=3, pad=3)
        axis.spines["bottom"].set_color("#888888")

    bars = counts.bar(patient_counts.index, patient_counts.values, color="#145579", width=0.53)
    counts.bar_label(bars, padding=2)
    counts.set_ylim(0, 375)
    counts.set_yticks([0, 100, 200, 300])
    counts.set_xticks(patient_counts.index)
    counts.set_ylabel("Patients")
    counts.set_xlabel("Specimens per patient")
    counts.set_title("(a) Beat AML specimen multiplicity", loc="left", fontweight="bold", fontsize=9)

    intervals.spines["left"].set_visible(False)
    intervals.tick_params(axis="y", length=0, pad=4)
    intervals.axvline(0, color="#666666", linewidth=0.8, linestyle="--", zorder=1)
    for y, (inputs, case) in enumerate(runs):
        (point, low, high), _, _ = fit_beataml(inputs, case, 1)
        color = "#843d26" if case.method == "row" else "#145579"
        intervals.errorbar(point, y, xerr=[[point - low], [high - point]], fmt="o",
                           color=color, capsize=3, linewidth=1.1, markersize=4, zorder=3)
    intervals.set_yticks(range(len(labels)), labels)
    intervals.set_ylim(3.45, -0.45)
    intervals.set_xlim(-0.135, 0.065)
    intervals.set_xticks([-0.12, -0.08, -0.04, 0, 0.04])
    intervals.set_xlabel(r"Paired Spearman $\Delta\rho$ ($S-G$)")
    intervals.set_title("(b) Bootstrap after copying rows", loc="left", fontweight="bold", fontsize=9)
    figure.savefig(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    draw(args.repo, args.workbook, args.output)
