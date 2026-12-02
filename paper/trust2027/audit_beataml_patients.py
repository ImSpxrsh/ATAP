"""Audit Beat AML sample grouping with the public sample-ID workbook."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

SEED = 20261204
N_RESAMPLES = 10000
SCORES = ("guardian", "executioner", "geometric", "arithmetic", "minimum")


def join_samples(table, workbook):
    data = pd.read_csv(table).dropna().reset_index(drop=True)
    mapping = pd.read_excel(
        workbook,
        sheet_name="sample_map",
        usecols=["dbgap_rnaseq_sample", "dbgap_subject_id", "patientId"],
        dtype="string",
    ).dropna(subset=["dbgap_rnaseq_sample"])
    mapping = mapping[mapping.dbgap_rnaseq_sample.isin(data.rnaseq_sample)]
    mapping = mapping.drop_duplicates()
    joined = data.merge(
        mapping, left_on="rnaseq_sample", right_on="dbgap_rnaseq_sample",
        how="left", validate="one_to_one",
    )
    if joined[["dbgap_subject_id", "patientId"]].isna().any().any():
        raise ValueError("Beat AML mapping is incomplete")
    pairs = joined[["dbgap_subject_id", "patientId"]].drop_duplicates()
    if pairs.dbgap_subject_id.duplicated().any() or pairs.patientId.duplicated().any():
        raise ValueError("The two patient identifiers do not define the same groups")
    return joined


def estimate(values):
    ranks = rankdata(values, axis=0)
    corr = np.corrcoef(ranks, rowvar=False)
    outcome = len(SCORES)
    associations = corr[:outcome, outcome]
    ge = corr[0, 1]
    gy = associations[0]
    partial = (associations[1] - ge * gy) / np.sqrt((1 - ge**2) * (1 - gy**2))
    return np.r_[associations, associations[2:] - gy, partial]


def run(table, workbook):
    joined = join_samples(table, workbook)
    groups = list(joined.groupby("dbgap_subject_id", sort=False).indices.values())
    g = joined.guardian_dependence.to_numpy()
    e = 1 - joined.executioner_availability.to_numpy()
    values = np.column_stack(
        (g, e, np.sqrt(g * e), (g + e) / 2, np.minimum(g, e), joined.r.to_numpy())
    )
    observed = estimate(values)
    collapsed = estimate(np.stack([np.median(values[group], axis=0) for group in groups]))
    rng = np.random.default_rng(SEED)
    bootstrap = np.stack([
        estimate(values[np.concatenate([groups[i] for i in draw])])
        for draw in rng.integers(len(groups), size=(N_RESAMPLES, len(groups)))
    ])
    intervals = np.quantile(bootstrap, [0.025, 0.975], axis=0).T
    labels = [f"{score}_rho" for score in SCORES]
    labels += [f"{score}_minus_guardian" for score in SCORES[2:]]
    labels += ["partial_executioner_rho"]
    sizes = pd.Series([len(group) for group in groups]).value_counts().sort_index()
    return {
        "seed": SEED,
        "n_resamples": N_RESAMPLES,
        "n_samples": len(joined),
        "n_patients": len(groups),
        "samples_per_patient": {str(k): int(v) for k, v in sizes.items()},
        "estimates": {
            key: {
                "sample_rho_or_difference": float(point),
                "patient_cluster_ci95": ci.tolist(),
                "patient_median_rho_or_difference": float(one_per_patient),
            }
            for key, point, ci, one_per_patient in zip(labels, observed, intervals, collapsed)
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--sample-map", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.repo / "outputs/tables/TIPPING_points_beataml.csv", args.sample_map)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    report = json.dumps(result, indent=2, allow_nan=False) + "\n"
    (args.output_dir / "beataml_patient_audit.json").write_text(report, encoding="utf-8")
    print(report, end="")


if __name__ == "__main__":
    main()
