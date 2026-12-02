"""Run three manifest checks on an external lme4 sleepstudy CSV."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from check_manifest import check_manifest


def run_examples(table):
    with table.open(newline="", encoding="utf-8-sig") as stream:
        counts = Counter(row["Subject"] for row in csv.DictReader(stream))
    if not counts or "" in counts:
        raise ValueError("expected nonempty Subject identifiers")

    score = {
        "id": "sleepstudy-days-v1",
        "label": "Study day",
        "definition": "Days column in the lme4 sleepstudy dataset",
        "orientation": "higher values indicate later study days",
    }
    base = {
        "score_id": score["id"],
        "score_orientation": score["orientation"],
        "outcome": "reaction time in milliseconds",
        "outcome_orientation": "higher values indicate a longer reaction time",
        "analysis_unit": "subject",
        "group_key": "Subject",
        "table": str(table.resolve()),
    }
    cases = {
        "pooled_rows": {"dependence": "independent"},
        "grouped_rows": {
            "dependence": "grouped",
            "grouping_method": "Subject-level random effects, as in the lme4 example",
        },
        "one_day_per_subject": {"dependence": "independent", "where": {"Days": "2"}},
    }
    with TemporaryDirectory() as tmp:
        outcomes = {}
        for case, fields in cases.items():
            manifest = {
                "version": 1,
                "scores": [score],
                "results": [{**base, **fields, "id": case}],
            }
            path = Path(tmp) / f"{case}.json"
            path.write_text(json.dumps(manifest), encoding="utf-8")
            outcomes[case] = check_manifest(path)

    return {"rows": sum(counts.values()), "subjects": len(counts), "diagnostics": outcomes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    result = run_examples(args.csv)
    print(json.dumps(result, indent=2))
    expected = [f"pooled_rows: {result['subjects']} repeated grouping IDs in independent rows"]
    return int(result["diagnostics"] != {
        "pooled_rows": expected,
        "grouped_rows": [],
        "one_day_per_subject": [],
    })


if __name__ == "__main__":
    raise SystemExit(main())
