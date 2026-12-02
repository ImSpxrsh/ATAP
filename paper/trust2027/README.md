# Reviewer audit for the drug-susceptibility case study

The dependency-free result-manifest checker and its example commands are documented in [MANIFEST.md](MANIFEST.md).

This supplement reproduces the paired ablation and the pooled-cell and donor-level analyses. It also redraws the manuscript figure. All inputs are processed tables. After installing the Python dependencies, the audit runs offline on a laptop.

From the repository root, run the verifier. It checks the manifest examples, compares
the regenerated numerical outputs to the saved results, and redraws the ablation figure.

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

The package starts from processed inputs. Raw-data acquisition and preprocessing are outside its scope.

Tested with Python 3.14.3 and the package versions below.
