"""Run the ATAP audit and check its saved numerical outputs."""

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def compare(expected, actual, field):
    if isinstance(expected, dict) and isinstance(actual, dict) and expected.keys() == actual.keys():
        for key in expected:
            compare(expected[key], actual[key], f"{field}.{key}")
    elif isinstance(expected, list) and isinstance(actual, list) and len(expected) == len(actual):
        for i, (left, right) in enumerate(zip(expected, actual)):
            compare(left, right, f"{field}[{i}]")
    elif isinstance(expected, float) and isinstance(actual, (float, int)):
        if not math.isclose(expected, actual, rel_tol=1e-9, abs_tol=1e-12):
            raise ValueError(f"{field}: expected {expected}, found {actual}")
    elif expected != actual:
        raise ValueError(f"{field}: saved result differs")


def run(script, *args, status=0, diagnostic=""):
    result = subprocess.run(
        [sys.executable, str(ROOT / script), *map(str, args)],
        text=True, capture_output=True,
    )
    if result.returncode != status or diagnostic not in result.stderr:
        raise RuntimeError(f"{script} exited {result.returncode}\n{result.stdout}{result.stderr}")



def verify_beataml_manifest(repo, workbook, out):
    from audit_beataml_patients import join_samples

    source = ROOT / "examples" / "beataml_patient_bootstrap.json"
    manifest = out / source.name
    shutil.copyfile(source, manifest)
    joined = join_samples(repo / "outputs/tables/TIPPING_points_beataml.csv", workbook)
    keys = joined[["rnaseq_sample", "dbgap_subject_id"]].rename(columns={
        "rnaseq_sample": "specimen_id",
        "dbgap_subject_id": "patient_id",
    })
    joined_file = out / "beataml_joined.csv"
    keys.to_csv(joined_file, index=False)
    run("check_manifest.py", manifest)
    with joined_file.open("a", encoding="utf-8") as stream:
        keys.iloc[[0]].to_csv(stream, index=False, header=False)
    run("check_manifest.py", manifest, status=1, diagnostic="repeated row IDs")
    joined_file.unlink()
    print("Verified Beat AML patient manifest and duplicate-specimen control", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sleepstudy", type=Path, help="optional external CSV")
    parser.add_argument("--beataml-map", type=Path, help="public Beat AML sample-ID workbook")
    parser.add_argument("--dietox", type=Path, help="pinned public dietox CSV for invariance tests")
    args = parser.parse_args()
    if args.dietox and not args.beataml_map:
        parser.error("--dietox requires --beataml-map")
    examples = ROOT / "examples"
    run("check_manifest.py", examples / "atap_corrected.json")
    for name, diagnostic in (
        ("pooled_cells_invalid", "6 repeated grouping IDs"),
        ("score_collision_invalid", "maps to ATAP-S-v1 and ATAP-V-v1"),
        ("orientation_invalid", "orientation disagrees with the registry"),
    ):
        run("check_manifest.py", examples / f"{name}.json", status=1, diagnostic=diagnostic)
    print("Verified four ATAP manifest cases", flush=True)
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        for script, name in (
            ("audit_ablation.py", "ablation_audit.json"),
            ("audit_singlecell.py", "singlecell_donor_audit.json"),
            ("audit_aggregation.py", "aggregation_audit.json"),
        ):
            run(script, ROOT.parents[1], out)
            expected = json.loads((ROOT / "audit" / name).read_text())
            actual = json.loads((out / name).read_text())
            compare(expected, actual, name)
            print(f"Verified {name}", flush=True)
        if args.beataml_map:
            name = "beataml_patient_audit.json"
            run("audit_beataml_patients.py", ROOT.parents[1], out, "--sample-map", args.beataml_map)
            expected = json.loads((ROOT / "audit" / name).read_text())
            actual = json.loads((out / name).read_text())
            compare(expected, actual, name)
            print(f"Verified {name}", flush=True)
            figure = out / "audit_comparison.pdf"
            verify_beataml_manifest(ROOT.parents[1], args.beataml_map, out)
            run("draw_case_figure.py", ROOT.parents[1], args.beataml_map, figure)
            if not figure.stat().st_size:
                raise RuntimeError("Case-study figure is empty")
            print("Regenerated the manuscript comparison figure", flush=True)
        if args.dietox:
            name = "invariance_audit.json"
            run("audit_invariance.py", ROOT.parents[1], out / name,
                "--beataml-map", args.beataml_map, "--dietox", args.dietox)
            expected = json.loads((ROOT / "audit" / name).read_text())
            actual = json.loads((out / name).read_text())
            compare(expected, actual, name)
            print(f"Verified {name}", flush=True)
        run("make_figures.py", out / "figures", out)
        if not (out / "figures" / "fig_audit.pdf").stat().st_size:
            raise RuntimeError("Ablation figure is empty")
        print("Regenerated the ablation figure", flush=True)
    if args.sleepstudy:
        run("sleepstudy_check.py", args.sleepstudy)
        print("Verified three external sleepstudy manifest cases")


if __name__ == "__main__":
    main()
