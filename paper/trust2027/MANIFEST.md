# Result manifest checker

Run from the repository root with Python 3. The checker uses only the standard library.

```sh
python3 paper/trust2027/check_manifest.py paper/trust2027/examples/atap_corrected.json
```

This command exits 0. The following commands exit 1 and print the violated check:

```sh
python3 paper/trust2027/check_manifest.py paper/trust2027/examples/pooled_cells_invalid.json
python3 paper/trust2027/check_manifest.py paper/trust2027/examples/score_collision_invalid.json
python3 paper/trust2027/check_manifest.py paper/trust2027/examples/orientation_invalid.json
```

The examples use processed ATAP tables. The three invalid manifests recreate specific failure conditions. They are illustrations based on the audit, rather than original files from the project history.

## Manifest format

The JSON object contains `version: 1`, a `scores` array, and a `results` array. Each score has a versioned `id`, a display `label`, a `definition`, and an `orientation`. Each result names its score ID and score orientation, its outcome and outcome orientation, its analysis unit, its input CSV, and the column containing grouping IDs. CSV paths are relative to the manifest.

Declare dependence as `independent` for one row per grouping ID. Declare it as `grouped` for multiple rows per grouping ID and provide a `grouping_method` that describes how the analysis accounts for grouping. An optional `where` object maps CSV columns to literal string values. The ATAP single-cell examples use `{"malignant": "True"}` to check the rows used in the audit.

The checker rejects labels assigned to multiple score IDs, inconsistencies between declared and registered score orientation, and repeated grouping IDs in data declared row-independent. For CI, run it as a command in the workflow that generates the reported results.

The checker verifies the declarations against one another and against CSV identifiers. It cannot establish whether the grouping key is scientifically appropriate, whether the analysis implements the declared model, whether score definitions are equivalent, or whether preprocessing was valid. The grouped example passes the declaration check. The included audit scripts separately perform the donor analysis.

## External example

The [lme4 sleepstudy dataset](https://lme4.github.io/lme4/reference/sleepstudy.html) has 180 rows
for 18 subjects. Run the optional example against the pinned Rdatasets CSV:

```sh
curl -fsSL https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/cc03c29690889dbe83089f5206e2422db8c3f71f/csv/lme4/sleepstudy.csv -o /tmp/sleepstudy.csv
python3 paper/trust2027/sleepstudy_check.py /tmp/sleepstudy.csv
```

The pooled-row manifest flags 18 repeated IDs. The grouped manifest and the manifest restricted
to one day per subject pass the structural check. This example checks the design declarations.
It does not fit or evaluate a reaction-time model. The source CSV is downloaded separately.


The optional `row_key` identifies distinct observations in the processed table.
The checker requires this column to be present and rejects missing or repeated IDs.
The `group_key` instead names the dependence grouping. For example, Beat AML has a
unique `specimen_id` per row but clusters by the `patient_id` obtained by joining
the public sample crosswalk. See `examples/beataml_patient_bootstrap.json`.
The full verifier creates and checks the temporary joined table when a workbook is
supplied. A manifest records the intended grouping and does not infer it from rows.
