"""Check score metadata and declared independence in a result manifest."""

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path


def require_text(record, fields, context):
    for field in fields:
        if not isinstance(record.get(field), str) or not record[field].strip():
            raise ValueError(f"{context}: {field} must be nonempty text")


def repeated_group_count(groups):
    return sum(count > 1 for key, count in groups.items() if key)


def check_independent_groups(ids):
    """Reject missing or repeated group IDs in the actual rows about to be tested."""
    if ids.empty or ids.isna().any():
        raise ValueError("empty data or missing grouping IDs")
    groups = Counter(str(value).strip() for value in ids)
    if "" in groups:
        raise ValueError("empty data or missing grouping IDs")
    repeated = repeated_group_count(groups)
    if repeated:
        raise ValueError(f"{repeated} repeated grouping IDs in independent rows")


def check_manifest(path):
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("version") != 1:
        raise ValueError("manifest version must be 1")
    if not isinstance(manifest.get("scores"), list) or not isinstance(manifest.get("results"), list):
        raise ValueError("scores and results must be arrays")
    if not manifest["results"]:
        raise ValueError("manifest must declare at least one result")

    errors, scores, labels, results = [], {}, {}, set()
    for score in manifest["scores"]:
        require_text(score, ("id", "label", "definition", "orientation"), "score")
        score_id = score["id"]
        label = " ".join(score["label"].split()).casefold()
        if score_id in scores:
            errors.append(f"duplicate score ID: {score_id}")
        if label in labels and labels[label] != score_id:
            errors.append(f"score label {score['label']!r} maps to {labels[label]} and {score_id}")
        scores[score_id] = score
        labels[label] = score_id

    for result in manifest["results"]:
        require_text(result, ("id", "score_id", "score_orientation", "outcome",
                              "outcome_orientation", "analysis_unit", "dependence",
                              "group_key", "table"), "result")
        result_id = result["id"]
        if result_id in results:
            errors.append(f"duplicate result ID: {result_id}")
        results.add(result_id)
        score = scores.get(result["score_id"])
        if not score:
            errors.append(f"{result_id}: unknown score ID {result['score_id']!r}")
        elif result["score_orientation"] != score["orientation"]:
            errors.append(f"{result_id}: score orientation disagrees with the registry")

        dependence = result["dependence"]
        if dependence not in {"independent", "grouped"}:
            errors.append(f"{result_id}: dependence must be independent or grouped")
            continue
        if dependence == "grouped":
            require_text(result, ("grouping_method",), result_id)

        group_key = result["group_key"]
        row_key = result.get("row_key")
        if row_key is not None:
            require_text(result, ("row_key",), result_id)
        where = result.get("where", {})
        if not isinstance(where, dict) or any(not isinstance(value, str) for value in where.values()):
            raise ValueError(f"{result_id}: where must map column names to text values")
        table = path.parent / result["table"]
        with table.open(encoding="utf-8-sig", newline="") as stream:
            rows = csv.DictReader(stream)
            columns = {group_key, *where}
            if row_key is not None:
                columns.add(row_key)
            missing = columns - set(rows.fieldnames or ())
            if missing:
                errors.append(f"{result_id}: missing CSV columns {', '.join(sorted(missing))}")
                continue
            groups, row_ids = Counter(), Counter()
            for row in rows:
                if all(row.get(column) == value for column, value in where.items()):
                    groups[(row.get(group_key) or "").strip()] += 1
                    if row_key is not None:
                        row_ids[(row.get(row_key) or "").strip()] += 1
        if row_key is not None:
            if not row_ids or "" in row_ids:
                errors.append(f"{result_id}: empty table or missing row IDs")
            repeated_rows = repeated_group_count(row_ids)
            if repeated_rows:
                errors.append(f"{result_id}: {repeated_rows} repeated row IDs")
        if not groups or "" in groups:
            errors.append(f"{result_id}: empty table or missing grouping IDs")
        if dependence == "independent":
            repeated = repeated_group_count(groups)
            if repeated:
                errors.append(f"{result_id}: {repeated} repeated grouping IDs in independent rows")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        errors = check_manifest(args.manifest)
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
        errors = [str(exc)]
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("Manifest checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
