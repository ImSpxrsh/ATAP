"""Compare numerical replay, metadata checks, and executable invariance tests."""

import argparse
from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm

from audit_beataml_patients import estimate, join_samples
from check_manifest import check_manifest

SEED = 9124
BOOTSTRAPS = 1000
DIETOX_SHA256 = "4d32f92a38aa031b20319dfd959f2503ca261ad6938060cdb809e7a679b2ba88"


@dataclass(frozen=True)
class Case:
    name: str
    fault: bool
    units: str = "unit"
    method: str = "grouped"
    score: str = "score"
    sign: int = 1
    ignore_score_encoding: bool = False
    independent_declaration: bool = False
    wrong_orientation_declaration: bool = False


def ordered_rows(rows):
    return rows.sort_values("observation", kind="stable").reset_index(drop=True)


def fit_singlecell(rows, case):
    if case.method == "row":
        by_state = [rows.loc[rows.monocytic == state, "score"] for state in (True, False)]
        p = stats.mannwhitneyu(*by_state).pvalue
        return np.array([-np.log10(p)]), np.arange(len(rows)), None
    ids = rows[case.units]
    medians = rows.loc[rows.eligible].groupby([case.units, "monocytic"]).score.median().unstack()
    differences = (medians[True] - medians[False]).to_numpy()
    p = stats.wilcoxon(differences[differences != 0], method="exact").pvalue
    return np.array([np.median(differences), p]), ids, None


def fit_beataml(rows, case, coding):
    score = rows[case.score].to_numpy() * case.sign
    reported_score = score if case.ignore_score_encoding else score * coding
    columns = np.column_stack((rows.guardian, rows.executioner, reported_score,
                               (rows.guardian + rows.executioner) / 2,
                               np.minimum(rows.guardian, rows.executioner), rows.r))
    point = estimate(columns)[5]
    if case.method == "row":
        ids = np.arange(len(rows))
        groups = np.arange(len(rows)).reshape(-1, 1)
    else:
        ids = rows[case.units]
        groups = list(rows.groupby(case.units, sort=False).indices.values())
    draws = np.random.default_rng(SEED).integers(len(groups), size=(BOOTSTRAPS, len(groups)))
    bootstrap = np.array([
        estimate(columns[np.concatenate([groups[i] for i in draw])])[5] for draw in draws
    ])
    return np.r_[point, np.quantile(bootstrap, [0.025, 0.975])], ids, reported_score


def fit_dietox(rows, case):
    model = sm.OLS(rows.Weight, sm.add_constant(rows.Time))
    if case.method == "row":
        fit = model.fit()
        ids = np.arange(len(rows))
    else:
        ids = rows[case.units]
        fit = model.fit(cov_type="cluster", cov_kwds={"groups": ids, "use_correction": False})
    return np.array([fit.params["Time"], fit.bse["Time"]]), ids, None


def same_numbers(a, b):
    return bool(np.allclose(a, b, rtol=0, atol=1e-10))


def same_partition(a, b):
    left = pd.factorize(np.asarray(a), sort=False)[0]
    right = pd.factorize(np.asarray(b), sort=False)[0]
    return bool(np.array_equal(left, right))


def static_manifest_rejects(rows, case):
    with TemporaryDirectory() as folder:
        path = Path(folder)
        rows.to_csv(path / "data.csv", index=False)
        result = {
            "id": case.name, "score_id": "target-v1",
            "score_orientation": "decreasing" if case.wrong_orientation_declaration else "increasing",
            "outcome": "analysis outcome", "outcome_orientation": "increasing",
            "analysis_unit": "reference unit", "group_key": "unit",
            "dependence": "independent" if case.independent_declaration else "grouped",
            "grouping_method": "reference analysis", "table": "data.csv",
        }
        manifest = {
            "version": 1,
            "scores": [{"id": "target-v1", "label": "target", "definition": "reference score",
                        "orientation": "increasing"}],
            "results": [result],
        }
        (path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return bool(check_manifest(path / "manifest.json"))


def evaluate(rows, cases, fit, score_reference=False):
    rows = ordered_rows(rows)
    replay_input = rows.copy()
    replicated = rows.loc[rows.index.repeat(4)].reset_index(drop=True)
    expected_score = np.sqrt(rows.guardian * rows.executioner) if score_reference else None
    results = []
    for case in cases:
        point, units, score = fit(rows, case, 1)
        # Historical mistakes can reproduce faithfully from their own code and inputs.
        replay, _, _ = fit(replay_input, case, 1)
        duplicate_point, _, _ = fit(replicated, case, 1)
        behavior = {"duplicate_rows": not same_numbers(point, duplicate_point)}
        if score_reference:
            reversed_rows = rows.assign(score=-rows.score, reverse_guardian=-rows.guardian)
            if case.score == "guardian":
                reencoded_case = replace(case, score="reverse_guardian")
            else:
                reencoded_case = case
            reencoded, _, _ = fit(reversed_rows, reencoded_case, -1)
            behavior["score_orientation"] = not same_numbers(point, reencoded)
        trace = {
            "unit_partition": not same_partition(units, rows.unit),
            "canonical_score": bool(score_reference and not same_numbers(score, expected_score)),
        }
        results.append({
            "case": case.name, "injected_fault": case.fault,
            "reported": point.tolist(), "four_copies": duplicate_point.tolist(),
            "replay_flag": not same_numbers(point, replay),
            "manifest_flag": static_manifest_rejects(rows, case),
            "behavioral_checks": behavior, "reference_checks": trace,
        })
    return results


def beataml_rows(repo, workbook):
    aml = join_samples(repo / "outputs/tables" / "TIPPING_points_beataml.csv", workbook)
    aml["observation"] = aml.rnaseq_sample
    aml["unit"] = aml.dbgap_subject_id
    aml["guardian"] = aml.guardian_dependence
    aml["executioner"] = 1 - aml.executioner_availability
    aml["score"] = np.sqrt(aml.guardian * aml.executioner)
    return aml


def run(repo, workbook, dietox):
    if hashlib.sha256(dietox.read_bytes()).hexdigest() != DIETOX_SHA256:
        raise ValueError("dietox CSV does not match the pinned public source")
    tables = repo / "outputs/tables"
    cells = pd.read_csv(tables / "SC_cells.csv").query("malignant").copy()
    cells["observation"] = cells.index
    cells["unit"] = cells["sample"]
    cells["score"] = cells.guardian_dependence
    original_counts = cells.groupby(["unit", "monocytic"]).size().unstack()
    cells["eligible"] = cells.unit.isin(original_counts.index[(original_counts >= 10).all(axis=1)])

    aml = beataml_rows(repo, workbook)

    pigs = pd.read_csv(dietox).rename(columns={"rownames": "observation", "Pig": "unit"})
    for rows in (cells, aml, pigs):
        rows["renamed_unit"] = pd.factorize(rows.unit)[0]
    common = [Case("reference", False), Case("renamed_units", False, units="renamed_unit"),
              Case("row_independence", True, method="row"),
              Case("declared_row_independence", True, method="row", independent_declaration=True)]
    score_cases = [
        Case("undeclared_sign_flip", True, sign=-1),
        Case("ignore_valid_orientation_encoding", True, ignore_score_encoding=True),
        Case("wrong_orientation_declaration", True, wrong_orientation_declaration=True),
        Case("substitute_guardian_score", True, score="guardian"),
        Case("resample_specimen_instead_of_patient", True, units="observation"),
    ]
    datasets = {
        "single_cell": evaluate(cells, common, lambda rows, case, _: fit_singlecell(rows, case)),
        "beat_aml": evaluate(aml, common + score_cases, fit_beataml, score_reference=True),
        "dietox": evaluate(pigs, common + [Case("cluster_by_row", True, units="observation")],
                           lambda rows, case, _: fit_dietox(rows, case)),
    }
    totals = {}
    for label in ("replay", "manifest", "behavior", "behavior_and_reference", "all_checks"):
        totals[label] = {"faults_flagged": 0, "faults_tested": 0, "controls_flagged": 0, "controls_tested": 0}
    for records in datasets.values():
        for record in records:
            behavior = any(record["behavioral_checks"].values())
            traced = any(record["reference_checks"].values())
            flags = (record["replay_flag"], record["manifest_flag"], behavior,
                     behavior or traced, behavior or traced or record["manifest_flag"])
            for label, flagged in zip(totals, flags):
                group = "faults" if record["injected_fault"] else "controls"
                totals[label][f"{group}_tested"] += 1
                totals[label][f"{group}_flagged"] += int(flagged)
    return {"bootstrap_draws": BOOTSTRAPS, "datasets": datasets, "totals": totals}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--beataml-map", type=Path, required=True)
    parser.add_argument("--dietox", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.repo, args.beataml_map, args.dietox)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(report["totals"], indent=2))


if __name__ == "__main__":
    main()
