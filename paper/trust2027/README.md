# Reviewer audit for the drug-susceptibility case study

The dependency-free result-manifest checker and its example commands are documented in [MANIFEST.md](MANIFEST.md).

This supplement reproduces the paired ablation and the pooled-cell and donor-level analyses. With the public Beat AML crosswalk, it also redraws the current manuscript figure. All inputs are processed tables. After installing the Python dependencies, the audit runs offline on a laptop.

From the repository root, run the verifier. It checks the manifest examples, compares
the regenerated numerical outputs to the saved results, and redraws the original sample-level ablation figure. The current manuscript reports patient-cluster intervals for Beat AML.

```sh
python -m pip install -r paper/trust2027/requirements.txt
python paper/trust2027/verify_audit.py
```

To retain the regenerated files, run:

```sh
python -m pip install -r paper/trust2027/requirements.txt
audit_dir=$(mktemp -d)
python paper/trust2027/audit_ablation.py . "$audit_dir"
python paper/trust2027/audit_singlecell.py . "$audit_dir"
python paper/trust2027/audit_aggregation.py . "$audit_dir"
python paper/trust2027/make_figures.py "$audit_dir/figures" "$audit_dir"
```

The package includes the expected JSON outputs under `paper/trust2027/audit/`. The ablation should recover paired differences of approximately −0.155 in DepMap and −0.032 in Beat AML. The pooled-cell test should recover *p* = 1.41 × 10⁻⁶⁹ and serves only to reproduce the original analysis. The donor analysis should recover four positive differences and one tie at the guardian-dependence endpoint, with a two-sided exact Wilcoxon *p* = 0.125 after removing the tie. Varying the minimum cells per group per donor across 1, 5, 10, and 20 should recover *p* values of 0.0625, 0.125, 0.125, and 0.125. The median guardian-rank difference after omitting each eligible donor ranges from 0.159 to 0.278.

The exploratory aggregation check compares the arithmetic mean and the minimum of the same ranked components against the guardian-only score, using 10,000 paired resamples. Both alternatives lower the point estimate in both cohorts, while only the DepMap minimum comparison has a 95% interval wholly below zero. This comparison does not vary the component definitions.

## Single-cell model sensitivity

The single-cell script passes the same processed frame used for the historical
Mann–Whitney calculation to a guarded test, which refuses the six repeated donor IDs
before constructing the test vectors. The script then runs the original historical
calculation explicitly for reproduction. This runtime check requires a caller-supplied
donor column and applies only to the wrapped test.

As a sensitivity analysis, the script fits a linear mixed model of the guardian rank
with a fixed effect for monocytic state and donor-specific intercepts and state slopes
using REML. The mean contrast is about 0.119 across all six donors and 0.114 across the
five donors with at least 10 cells per state. Both optimizers warn about a variance
estimate near the boundary. The model is descriptive with so few donors.

## Beat AML patient grouping

The [public Beat AML 2 sample workbook](https://biodev.github.io/BeatAML2/) maps all 367
analysis samples to 338 coded patients. The script checks that the two patient-ID columns
give the same groups. It uses 10,000 patient-cluster resamples, and repeats the correlations
after collapsing every score and response to a within-patient median. It writes aggregate
results only. Download the pinned workbook separately:

```sh
curl -fsSL https://media.githubusercontent.com/media/biodev/beataml2.0_data/6e403e142469dfb8ab20af0a4e6bf0fdaaf474e8/beataml_waves1to4_sample_mapping.xlsx -o /tmp/beataml_sample_map.xlsx
python paper/trust2027/verify_audit.py --beataml-map /tmp/beataml_sample_map.xlsx
```

Workbook SHA-256: `5581140cedd3348ec78bed878c27aa12c9538a5fab115324b91ca56aa138f0fc`.
The expected cluster-bootstrap results are in `audit/beataml_patient_audit.json`.
The same command verifies the Beat AML manifest in
`examples/beataml_patient_bootstrap.json`, including the row key against the joined
inputs. The temporary CSV with patient and specimen identifiers is removed and is
not committed. A separate command retains the diagnostic figure:

```sh
python paper/trust2027/draw_case_figure.py . /tmp/beataml_sample_map.xlsx /tmp/audit_comparison.pdf
```

The figure shows specimen multiplicity and the 1,000-draw bootstrap comparison
before and after copying each input row four times.
The sample-level Beat AML intervals in the original ablation and aggregation JSON files
are retained for comparison. Use the patient-cluster intervals in the current manuscript.

The package starts from processed inputs. Raw-data acquisition and preprocessing are outside its scope.

Tested with Python 3.14.3 and the package versions below.

## Executable invariance tests

The tests rerun three analysis adapters after copying every row four times with
its original unit label. The Beat AML adapter is also run after reversing the
numeric score encoding and its polarity declaration together. The `dietox`
adapter uses the public Weight-on-Time example data with OLS and uncorrected
pig-cluster sandwich uncertainty. It is an independent dataset and a new adapter,
not a reproduction of the published mixed model.

The benchmark includes controlled errors in the analysis or its declarations and
valid controls using original or renamed unit IDs. The numerical replay baseline
compares two fresh runs of the same candidate with fixed inputs and seeds.
The manifest runs on the candidate declarations. The reference checks compare
the partition actually used and the canonical score actually consumed against
independently specified expectations. Reported counts apply only to these fixtures.

Download the pinned CSV, with SHA-256
`4d32f92a38aa031b20319dfd959f2503ca261ad6938060cdb809e7a679b2ba88`.

```sh
curl -fsSL https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/cc03c29690889dbe83089f5206e2422db8c3f71f/csv/geepack/dietox.csv -o /tmp/dietox.csv
python paper/trust2027/verify_audit.py --beataml-map /path/to/beataml_waves1to4_sample_mapping.xlsx --dietox /tmp/dietox.csv
```
